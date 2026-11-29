"""SQLite y carpeta de subidas temporales: los tests no necesitan MySQL, OpenAI ni red."""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="moonline-tests-")

# Antes de importar la app: las variables de entorno tienen prioridad sobre el .env
os.environ.update(
    {
        "DATABASE_URL": f"sqlite:///{_TMP}/test.db",
        "JWT_SECRET": "clave-solo-para-tests-0123456789-abcdefghijklmnop",
        "OPENAI_API_KEY": "sk-test-no-se-usa",
        "PASSWORD_CHECK_PWNED": "false",
        "RATE_LIMIT_ENABLED": "false",
        "UPLOAD_DIR": f"{_TMP}/uploads",
        "DOCS_ENABLED": "true",
        "COOKIE_SECURE": "false",  # el cliente de tests usa http://testserver
    }
)

import shutil  # noqa: E402

import pytest  # noqa: E402
from argon2 import PasswordHasher  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402

from app.core import fuerza_bruta, security  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.rate_limit import limiter  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.models.base import Base  # noqa: E402


# SQLite no comprueba claves ajenas por defecto; MySQL sí
@event.listens_for(engine, "connect")
def _activar_claves_ajenas(conexion, _):
    conexion.execute("PRAGMA foreign_keys=ON")


# En MySQL los nombres de índice son por tabla; en SQLite son globales
for _tabla in Base.metadata.tables.values():
    for _indice in _tabla.indexes:
        if not _indice.name.startswith(_tabla.name):
            _indice.name = f"{_tabla.name}_{_indice.name}"

# Argon2 con parámetros mínimos en los tests: los de producción tardan decenas de ms por hash
security._argon2 = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

PASSWORD = "luna-llena-sobre-el-mar"


@pytest.fixture(autouse=True)
def bd_limpia():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    shutil.rmtree(settings.UPLOAD_DIR, ignore_errors=True)
    settings.UPLOAD_DIR.mkdir(parents=True)
    fuerza_bruta.reiniciar()
    limiter.reset()
    yield


@pytest.fixture
def db():
    sesion = SessionLocal()
    yield sesion
    sesion.close()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def crear_usuario(client: TestClient, nombre: str) -> dict:
    """Crea un usuario en la BD, inicia sesión y devuelve su id, token y cabeceras."""
    with SessionLocal() as s:
        u = Usuario(
            nombre_usuario=nombre,
            nombre=nombre.title(),
            apellido="Prueba",
            email=f"{nombre}@ejemplo.com",
            password=security.hash_password(PASSWORD),
            rol="USER",
        )
        s.add(u)
        s.commit()
        id_usuario = u.id_usuario

    r = client.post("/login", json={"email": f"{nombre}@ejemplo.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"id": id_usuario, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest.fixture
def ana(client):
    return crear_usuario(client, "ana")


@pytest.fixture
def bruno(client):
    return crear_usuario(client, "bruno")


@pytest.fixture
def asistente_ana(client, ana) -> int:
    r = client.post("/asistentes", json={"nombre": "Asistente de Ana"}, headers=ana["headers"])
    assert r.status_code == 200, r.text
    return r.json()["id_asistente"]
