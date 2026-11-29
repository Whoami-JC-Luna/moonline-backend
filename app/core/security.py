import hashlib
import secrets
import unicodedata
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import settings

# Argon2id con los parámetros por defecto de argon2-cffi (perfil de RFC 9106 para poca memoria:
# 64 MiB, 3 iteraciones, 4 hilos), por encima del mínimo de OWASP.
_argon2 = PasswordHasher()


def normalizar_password(password: str) -> bytes:
    """NFKC + UTF-8 antes del hash."""
    return unicodedata.normalize("NFKC", password).encode("utf-8")


def hash_password(password: str) -> str:
    return _argon2.hash(normalizar_password(password))


# Si el email no existe se verifica contra este hash, para que el tiempo de respuesta
# no revele qué cuentas existen.
_HASH_RELLENO = _argon2.hash(b"moonline-hash-de-relleno")


def verificar_password(password_plano: str, password_hash: str | None) -> bool:
    """Admite Argon2id y, para usuarios anteriores, bcrypt (ver `necesita_rehash`)."""
    datos = normalizar_password(password_plano)
    if not password_hash:
        _verificar_argon2(_HASH_RELLENO, datos)  # gasta el mismo tiempo que un usuario real
        return False
    if password_hash.startswith("$2"):
        # bcrypt ignora lo que pase de 72 bytes: se rechaza en vez de truncar
        return len(datos) <= 72 and _verificar_bcrypt(datos, password_hash)
    return _verificar_argon2(password_hash, datos)


def _verificar_argon2(password_hash: str, datos: bytes) -> bool:
    try:
        return _argon2.verify(password_hash, datos)
    except (VerificationError, InvalidHashError):
        return False


def _verificar_bcrypt(datos: bytes, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(datos, password_hash.encode("ascii"))
    except ValueError:  # hash con formato inválido en la BD
        return False


def necesita_rehash(password_hash: str | None) -> bool:
    """True si el hash es bcrypt o Argon2 con parámetros más débiles que los actuales."""
    if not password_hash:
        return False
    if password_hash.startswith("$2"):
        return True
    try:
        return _argon2.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def verificar_password_simulada(password_plano: str) -> None:
    verificar_password(password_plano, None)


def crear_token_jwt(id_usuario: int, rol: str | None, id_sesion: str) -> str:
    """JWT con usuario, rol y sesión (`sid`). Sin datos personales."""
    ahora = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(id_usuario),
        "sid": id_sesion,
        "rol": rol or "USER",
        "iat": ahora,
        "nbf": ahora,
        "exp": ahora + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decodificar_token_jwt(token: str) -> dict[str, Any] | None:
    """Payload del token, o None si no es válido. Algoritmo fijado para evitar `alg: none`."""
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["exp", "iat", "sub", "sid", "iss", "aud"]},
        )
    except jwt.PyJWTError:
        return None


def generar_refresh_token() -> tuple[str, str]:
    """(token para el cliente, hash para la BD)."""
    token = secrets.token_urlsafe(32)
    return token, hash_refresh_token(token)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
