import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core import fuerza_bruta
from app.core.config import settings
from app.main import app
from tests.conftest import PASSWORD

MAL = {"email": "ana@ejemplo.com", "password": "incorrecta-123456"}
BIEN = {"email": "ana@ejemplo.com", "password": PASSWORD}


def _desde(ip: str) -> TestClient:
    return TestClient(app, client=(ip, 40000))


def _fallar(cliente: TestClient, veces: int) -> None:
    for _ in range(veces):
        cliente.post("/login", json=MAL)


@pytest.fixture
def captcha_activo(monkeypatch):
    """Turnstile configurado con Cloudflare simulado: solo acepta "token-bueno"."""
    monkeypatch.setattr(settings, "TURNSTILE_SECRET_KEY", SecretStr("clave-secreta-de-pruebas"))
    llamadas = []

    def siteverify(url, data, timeout):
        llamadas.append(data)
        ok = data["response"] == "token-bueno"
        return httpx.Response(
            200,
            json={"success": ok, "action": "login", "error-codes": [] if ok else ["invalid-input-response"]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("app.services.captcha.httpx.post", siteverify)
    return llamadas


def test_un_atacante_no_puede_dejar_fuera_a_la_victima(ana):
    bruno, ana_cliente = _desde("203.0.113.66"), _desde("198.51.100.10")
    _fallar(bruno, settings.LOGIN_MAX_INTENTOS)

    assert bruno.post("/login", json=BIEN).status_code == 429
    assert ana_cliente.post("/login", json=BIEN).status_code == 200


def test_la_espera_crece_con_cada_fallo(ana, monkeypatch):
    reloj = [1_000.0]
    monkeypatch.setattr(fuerza_bruta.time, "monotonic", lambda: reloj[0])
    atacante = _desde("203.0.113.66")

    _fallar(atacante, settings.LOGIN_MAX_INTENTOS)
    primera = fuerza_bruta.segundos_de_espera(MAL["email"], "203.0.113.66")

    reloj[0] += primera
    _fallar(atacante, 1)
    segunda = fuerza_bruta.segundos_de_espera(MAL["email"], "203.0.113.66")

    assert primera == 60 and segunda == 120
    reloj[0] += 10_000
    assert fuerza_bruta.segundos_de_espera(MAL["email"], "203.0.113.66") == 0


def test_la_espera_tiene_tope(monkeypatch):
    reloj = [1_000.0]
    monkeypatch.setattr(fuerza_bruta.time, "monotonic", lambda: reloj[0])
    for _ in range(settings.LOGIN_MAX_INTENTOS + 10):
        fuerza_bruta.registrar_fallo("x@ejemplo.com", "203.0.113.66")
    assert fuerza_bruta.segundos_de_espera("x@ejemplo.com", "203.0.113.66") <= settings.LOGIN_ESPERA_MAX_MINUTOS * 60


def test_ataque_distribuido_pide_captcha_y_no_bloquea(ana, captcha_activo):
    botnet = [_desde(f"203.0.113.{i}") for i in range(1, 4)]
    for bot in botnet:
        _fallar(bot, 4)  # por debajo del límite por IP
    assert fuerza_bruta.requiere_captcha(MAL["email"])

    ana_cliente = _desde("198.51.100.10")
    sin_captcha = ana_cliente.post("/login", json=BIEN)
    assert sin_captcha.status_code == 403 and "CAPTCHA" in sin_captcha.json()["detail"]

    assert ana_cliente.post("/login", json={**BIEN, "captcha_token": "token-falso"}).status_code == 403
    assert ana_cliente.post("/login", json={**BIEN, "captcha_token": "token-bueno"}).status_code == 200

    assert captcha_activo[-1]["remoteip"] == "198.51.100.10"


def test_captcha_falla_en_cerrado_si_cloudflare_no_responde(ana, captcha_activo, monkeypatch):
    for i in range(settings.LOGIN_UMBRAL_CAPTCHA):
        fuerza_bruta.registrar_fallo(MAL["email"], f"203.0.113.{i}")

    def caido(*a, **k):
        raise httpx.ConnectTimeout("sin conexión")

    monkeypatch.setattr("app.services.captcha.httpx.post", caido)
    r = _desde("198.51.100.10").post("/login", json={**BIEN, "captcha_token": "token-bueno"})
    assert r.status_code == 503


def test_captcha_de_otra_accion_rechazado(ana, monkeypatch):
    monkeypatch.setattr(settings, "TURNSTILE_SECRET_KEY", SecretStr("clave"))
    monkeypatch.setattr(
        "app.services.captcha.httpx.post",
        lambda url, data, timeout: httpx.Response(
            200, json={"success": True, "action": "registro"}, request=httpx.Request("POST", url)
        ),
    )
    for i in range(settings.LOGIN_UMBRAL_CAPTCHA):
        fuerza_bruta.registrar_fallo(MAL["email"], f"203.0.113.{i}")
    r = _desde("198.51.100.10").post("/login", json={**BIEN, "captcha_token": "de-otro-formulario"})
    assert r.status_code == 403


def test_sin_captcha_configurado_la_cuenta_nunca_se_bloquea(ana):
    assert settings.TURNSTILE_SECRET_KEY is None
    for i in range(settings.LOGIN_UMBRAL_CAPTCHA * 2):
        fuerza_bruta.registrar_fallo(MAL["email"], f"203.0.113.{i}")
    assert _desde("198.51.100.10").post("/login", json=BIEN).status_code == 200


def test_login_correcto_no_borra_el_contador_de_la_cuenta(ana, captcha_activo):
    for i in range(settings.LOGIN_UMBRAL_CAPTCHA):
        fuerza_bruta.registrar_fallo(MAL["email"], f"203.0.113.{i}")
    assert _desde("198.51.100.10").post("/login", json={**BIEN, "captcha_token": "token-bueno"}).status_code == 200
    assert fuerza_bruta.requiere_captcha(MAL["email"])
