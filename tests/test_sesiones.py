from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.main import app
from app.models import RefreshToken, Sesion
from tests.conftest import PASSWORD

COOKIE = settings.REFRESH_COOKIE_NAME
FRONTEND = settings.CORS_ORIGINS[0]


def _login(client: TestClient, email: str = "ana@ejemplo.com", password: str = PASSWORD):
    r = client.post("/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r


def _auth(r) -> dict:
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _refrescar(client: TestClient, refresh: str | None = None):
    """POST /auth/refresh con la cookie indicada o, si no se indica, la del cliente."""
    if refresh is not None:
        client.cookies.clear()
        client.cookies.set(COOKIE, refresh)
    return client.post("/auth/refresh", headers={"Origin": FRONTEND})


def test_login_entrega_access_corto_y_refresh_en_cookie_protegida(client, ana):
    r = _login(client)
    cuerpo = r.json()

    assert cuerpo["expires_in"] == settings.JWT_EXPIRE_MINUTES * 60 <= 15 * 60
    assert "refresh_token" not in cuerpo

    cookie = r.headers["set-cookie"].lower()
    assert f"{COOKIE}=" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/auth/refresh" in cookie

    payload = jwt.decode(cuerpo["access_token"], options={"verify_signature": False})
    assert payload["sid"] and payload["sub"] == str(ana["id"])


def test_cookie_secure_en_produccion(client, ana, monkeypatch):
    monkeypatch.setattr(settings, "COOKIE_SECURE", True)
    assert "secure" in _login(client).headers["set-cookie"].lower()


def test_en_bd_solo_se_guarda_el_hash_del_refresh(client, db, ana):
    refresh = _login(client).cookies[COOKIE]
    hashes = [t.token_hash for t in db.scalars(select(RefreshToken)).all()]
    assert hashes and refresh not in hashes
    assert all(len(h) == 64 for h in hashes)


def test_refresh_rota_el_token_y_da_un_access_valido(client, ana):
    viejo = _login(client).cookies[COOKIE]

    r = _refrescar(client, viejo)
    assert r.status_code == 200, r.text
    nuevo = r.cookies[COOKIE]
    assert nuevo != viejo
    assert client.get("/usuarios/me", headers=_auth(r)).status_code == 200


def test_reutilizar_un_refresh_revoca_la_sesion_entera(client, ana):
    """El atacante copia el refresh token y el usuario lo usa antes que él."""
    login = _login(client)
    robado = login.cookies[COOKIE]

    legitimo = _refrescar(client, robado)
    assert legitimo.status_code == 200

    ataque = _refrescar(client, robado)
    assert ataque.status_code == 401
    assert f'{COOKIE}=""' in ataque.headers["set-cookie"] or "max-age=0" in ataque.headers["set-cookie"].lower()

    assert _refrescar(client, legitimo.cookies[COOKIE]).status_code == 401
    assert client.get("/usuarios/me", headers=_auth(legitimo)).status_code == 401
    assert client.get("/usuarios/me", headers=_auth(login)).status_code == 401


def test_refresh_sin_cookie_o_inventado(client, ana):
    client.cookies.clear()
    assert client.post("/auth/refresh", headers={"Origin": FRONTEND}).status_code == 401
    assert _refrescar(client, "inventado-por-un-atacante").status_code == 401


def test_refresh_desde_otra_web_rechazado(client, ana):
    _login(client)
    r = client.post("/auth/refresh", headers={"Origin": "https://web-maliciosa.com"})
    assert r.status_code == 403


def test_sesion_caducada(client, db, ana):
    login = _login(client)
    sid = jwt.decode(login.json()["access_token"], options={"verify_signature": False})["sid"]
    db.get(Sesion, sid).expira_max = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    db.commit()

    assert client.get("/usuarios/me", headers=_auth(login)).status_code == 401
    assert _refrescar(client).status_code == 401


def test_logout_invalida_al_momento_solo_esa_sesion(ana):
    portatil, movil = TestClient(app), TestClient(app)
    sesion_portatil, sesion_movil = _login(portatil), _login(movil)

    r = portatil.post("/auth/logout", headers=_auth(sesion_portatil))
    assert r.status_code == 200

    assert portatil.get("/usuarios/me", headers=_auth(sesion_portatil)).status_code == 401
    assert _refrescar(portatil, sesion_portatil.cookies[COOKIE]).status_code == 401
    assert movil.get("/usuarios/me", headers=_auth(sesion_movil)).status_code == 200


def test_logout_de_todas_las_sesiones(ana):
    portatil, movil = TestClient(app), TestClient(app)
    sesion_portatil, sesion_movil = _login(portatil), _login(movil)

    r = portatil.post("/auth/logout-todas", headers=_auth(sesion_portatil))
    assert r.status_code == 200 and r.json()["sesiones_cerradas"] == 3  # portátil, móvil y la del fixture

    for c, s in ((portatil, sesion_portatil), (movil, sesion_movil)):
        assert c.get("/usuarios/me", headers=_auth(s)).status_code == 401
        assert _refrescar(c, s.cookies[COOKIE]).status_code == 401


def test_cambiar_password_cierra_las_demas_sesiones(ana):
    portatil, atacante = TestClient(app), TestClient(app)
    mia, del_atacante = _login(portatil), _login(atacante)
    nueva = "marea-alta-en-la-bahia"

    mal = portatil.put(
        "/usuarios/me/password",
        json={"password_actual": "no-es-la-mia-123", "password_nueva": nueva},
        headers=_auth(mia),
    )
    assert mal.status_code == 400

    r = portatil.put(
        "/usuarios/me/password", json={"password_actual": PASSWORD, "password_nueva": nueva}, headers=_auth(mia)
    )
    assert r.status_code == 200, r.text

    assert portatil.get("/usuarios/me", headers=_auth(mia)).status_code == 200
    assert atacante.get("/usuarios/me", headers=_auth(del_atacante)).status_code == 401
    assert _refrescar(atacante, del_atacante.cookies[COOKIE]).status_code == 401

    assert portatil.post("/login", json={"email": "ana@ejemplo.com", "password": PASSWORD}).status_code == 400
    _login(portatil, password=nueva)


def test_cambiar_password_aplica_la_politica(client, ana):
    r = client.put(
        "/usuarios/me/password",
        json={"password_actual": PASSWORD, "password_nueva": "corta"},
        headers=ana["headers"],
    )
    assert r.status_code == 422
