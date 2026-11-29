from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from tests.conftest import PASSWORD

ENDPOINTS_PROTEGIDOS = [
    ("POST", "/auth/logout"),
    ("POST", "/auth/logout-todas"),
    ("GET", "/usuarios/me"),
    ("PUT", "/usuarios/me/password"),
    ("POST", "/asistentes"),
    ("POST", "/configuracion-asistente"),
    ("GET", "/asistentes/usuario/1"),
    ("GET", "/asistentes/usuario/1/con-config"),
    ("DELETE", "/asistentes/1"),
    ("POST", "/tareas"),
    ("GET", "/tareas/usuario/1"),
    ("PATCH", "/tareas/1"),
    ("DELETE", "/tareas/1"),
    ("POST", "/notas"),
    ("GET", "/notas"),
    ("GET", "/notas/asistente/1"),
    ("PATCH", "/notas/1"),
    ("DELETE", "/notas/1"),
    ("POST", "/eventos"),
    ("GET", "/eventos/usuario/1"),
    ("GET", "/eventos/asistente/1"),
    ("DELETE", "/eventos/1"),
    ("GET", "/documentos/usuario/1"),
    ("GET", "/documentos/asistente/1"),
    ("POST", "/documentos/subir"),
    ("GET", "/documentos/1/archivo"),
    ("DELETE", "/documentos/1"),
    ("POST", "/api/chat/1"),
]


@pytest.mark.parametrize("metodo,ruta", ENDPOINTS_PROTEGIDOS)
def test_endpoint_sin_token_devuelve_401(client, metodo, ruta):
    r = client.request(metodo, ruta)
    assert r.status_code == 401, f"{metodo} {ruta} no está protegido"


def test_todas_las_rutas_estan_en_la_lista(client):
    """Un endpoint nuevo debe clasificarse como público o añadirse a ENDPOINTS_PROTEGIDOS."""
    # /auth/refresh se autentica con la cookie (test_sesiones.py)
    publicos = {("POST", "/login"), ("POST", "/token"), ("POST", "/auth/refresh"), ("POST", "/usuarios"), ("GET", "/")}
    rutas = client.get("/openapi.json").json()["paths"]
    for ruta, metodos in rutas.items():
        for metodo in metodos:
            clave = (metodo.upper(), ruta)
            if clave in publicos:
                continue
            normalizada = (
                clave[0],
                ruta.replace("{id_usuario}", "1")
                .replace("{id_asistente}", "1")
                .replace("{id_tarea}", "1")
                .replace("{id_nota}", "1")
                .replace("{id_evento}", "1")
                .replace("{id_documento}", "1"),
            )
            assert normalizada in ENDPOINTS_PROTEGIDOS, f"Ruta sin clasificar: {clave}"


def _token(**cambios) -> str:
    ahora = datetime.now(UTC)
    payload = {
        "sub": "1",
        "rol": "USER",
        "iat": ahora,
        "exp": ahora + timedelta(minutes=5),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
    }
    payload.update(cambios)
    return jwt.encode(payload, cambios.pop("_clave", settings.JWT_SECRET), algorithm="HS256")


@pytest.mark.parametrize(
    "token",
    [
        "no-es-un-token",
        _token(exp=datetime.now(UTC) - timedelta(minutes=1)),  # caducado
        _token(iss="otro-emisor"),
        _token(aud="otra-app"),
        jwt.encode({"sub": "1"}, "clave-de-un-atacante-con-32-caracteres!!", algorithm="HS256"),  # firma falsa
    ],
    ids=["basura", "caducado", "emisor", "audiencia", "firma"],
)
def test_tokens_invalidos_rechazados(client, ana, token):
    r = client.get("/usuarios/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_token_alg_none_rechazado(client, ana):
    import base64
    import json

    def b64(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()

    token = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64({'sub': str(ana['id'])})}."
    r = client.get("/usuarios/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_token_valido_y_sin_datos_personales(client, ana):
    r = client.get("/usuarios/me", headers=ana["headers"])
    assert r.status_code == 200
    assert "password" not in r.json()

    payload = jwt.decode(ana["token"], options={"verify_signature": False})
    assert "email" not in payload and payload["sub"] == str(ana["id"])


def test_login_no_revela_si_el_email_existe(client, ana):
    no_existe = client.post("/login", json={"email": "nadie@ejemplo.com", "password": "loquesea12345"})
    mal_password = client.post("/login", json={"email": "ana@ejemplo.com", "password": "loquesea12345"})
    assert no_existe.status_code == mal_password.status_code == 400
    assert no_existe.json() == mal_password.json()


def test_espera_tras_intentos_fallidos_desde_la_misma_ip(client, ana):
    for _ in range(settings.LOGIN_MAX_INTENTOS):
        client.post("/login", json={"email": "ana@ejemplo.com", "password": "incorrecta-123456"})

    r = client.post("/login", json={"email": "ana@ejemplo.com", "password": PASSWORD})
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0


def test_espera_no_revela_cuentas(client):
    for _ in range(settings.LOGIN_MAX_INTENTOS):
        client.post("/login", json={"email": "fantasma@ejemplo.com", "password": "incorrecta-123456"})
    r = client.post("/login", json={"email": "fantasma@ejemplo.com", "password": "incorrecta-123456"})
    assert r.status_code == 429


def test_login_con_campos_ausentes(client):
    r = client.post("/login", json={"email": "ana@ejemplo.com"})
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)  # mensaje legible para el frontend
