import pytest
from sqlalchemy import select

from app.models import Usuario

VALIDO = {
    "nombre_usuario": "carla",
    "nombre": "Carla",
    "apellido": "Ruiz",
    "email": "carla@ejemplo.com",
    "password": "marea-de-octubre-azul",
    "fecha_nacimiento": "1999-05-10",
}


def test_registro_correcto_guarda_hash_argon2id(client, db):
    r = client.post("/usuarios", json=VALIDO)
    assert r.status_code == 201, r.text
    assert "password" not in r.json()

    usuario = db.scalars(select(Usuario).filter_by(email="carla@ejemplo.com")).one()
    assert usuario.password.startswith("$argon2id$") and VALIDO["password"] not in usuario.password
    assert usuario.rol == "USER"


@pytest.mark.parametrize(
    "password",
    [
        "corta",
        "catorce-letras",  # 14: por debajo del mínimo de 15
        "passwordpassword",  # lista de contraseñas comunes
        "aaaaaaaaaaaaaaa",  # predecible
        "carla-es-mi-nombre",  # contiene el nombre de usuario
        "mi-cuenta-moonline",  # contiene el nombre del servicio
        "x" * 65,  # demasiado larga
    ],
)
def test_politica_de_contrasenas(client, password):
    r = client.post("/usuarios", json={**VALIDO, "password": password})
    assert r.status_code == 422, password


def test_sin_reglas_de_composicion(client):
    r = client.post("/usuarios", json={**VALIDO, "password": "me gusta mucho el cafe con leche"})
    assert r.status_code == 201


def test_duplicado_no_revela_que_campo_existe(client):
    client.post("/usuarios", json=VALIDO)
    mismo_email = client.post("/usuarios", json={**VALIDO, "nombre_usuario": "otra"})
    mismo_usuario = client.post("/usuarios", json={**VALIDO, "email": "otra@ejemplo.com"})
    assert mismo_email.status_code == mismo_usuario.status_code == 409
    assert mismo_email.json() == mismo_usuario.json()


def test_no_se_puede_asignar_rol(client, db):
    client.post("/usuarios", json={**VALIDO, "rol": "ADMIN", "verificado": 1})
    assert db.scalars(select(Usuario).filter_by(email="carla@ejemplo.com")).one().rol == "USER"


@pytest.mark.parametrize(
    "cambio",
    [
        {"fecha_nacimiento": "2020-01-01"},  # menor de 14 años
        {"fecha_nacimiento": "2999-01-01"},  # futuro
        {"avatar_url": "javascript:alert(1)"},  # XSS
        {"nombre_usuario": "<script>"},
        {"email": "no-es-un-email"},
    ],
)
def test_validacion_de_datos(client, cambio):
    assert client.post("/usuarios", json={**VALIDO, **cambio}).status_code == 422


def test_contrasena_filtrada_hibp(client, monkeypatch):
    from app.core import politica_password

    monkeypatch.setattr(politica_password.settings, "PASSWORD_CHECK_PWNED", True)
    monkeypatch.setattr(politica_password, "password_filtrada", lambda p: True)
    r = client.post("/usuarios", json=VALIDO)
    assert r.status_code == 422
    assert "filtraciones" in r.json()["detail"]
