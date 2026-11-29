import bcrypt
from sqlalchemy import select

from app.core.security import hash_password, necesita_rehash, verificar_password
from app.models import Usuario
from tests.conftest import PASSWORD


def _usuario_con_hash_bcrypt(db) -> Usuario:
    hash_antiguo = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
    usuario = Usuario(nombre_usuario="dario", email="dario@ejemplo.com", password=hash_antiguo, rol="USER")
    db.add(usuario)
    db.commit()
    return usuario


def _hash_guardado(db) -> str:
    db.expire_all()
    return db.scalars(select(Usuario.password).filter_by(email="dario@ejemplo.com")).one()


def test_los_hashes_nuevos_son_argon2id():
    h = hash_password(PASSWORD)
    assert h.startswith("$argon2id$")
    assert verificar_password(PASSWORD, h)
    assert not verificar_password("otra-contrasena-larga", h)
    assert not necesita_rehash(h)


def test_un_hash_bcrypt_se_migra_a_argon2id_al_iniciar_sesion(client, db):
    _usuario_con_hash_bcrypt(db)
    assert necesita_rehash(_hash_guardado(db))

    r = client.post("/login", json={"email": "dario@ejemplo.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert _hash_guardado(db).startswith("$argon2id$")

    assert client.post("/login", json={"email": "dario@ejemplo.com", "password": PASSWORD}).status_code == 200


def test_un_login_fallido_no_migra_el_hash(client, db):
    _usuario_con_hash_bcrypt(db)
    client.post("/login", json={"email": "dario@ejemplo.com", "password": "incorrecta-123456"})
    assert _hash_guardado(db).startswith("$2b$")


def test_usuario_inexistente_nunca_se_valida():
    assert not verificar_password("moonline-hash-de-relleno", None)
