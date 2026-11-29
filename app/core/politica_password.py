"""Política de contraseñas (NIST SP 800-63B-4): longitud, contraseñas comunes y filtradas, sin reglas de composición."""

import hashlib
import logging

import httpx

from app.core.config import settings
from app.core.security import normalizar_password

logger = logging.getLogger("moonline.seguridad")

# Contraseñas habituales largas (las cortas ya las rechaza la longitud mínima)
_COMUNES = {
    "123456789012",
    "1234567890123",
    "12345678901234",
    "123456789012345",
    "1234567890qwerty",
    "qwertyuiopasdf",
    "qwertyuiop123",
    "qwerty123456",
    "qwertyqwerty",
    "asdfghjkl123",
    "passwordpassword",
    "password1234",
    "password12345",
    "password123456",
    "contraseña123",
    "contrasena1234",
    "contraseña1234",
    "administrador",
    "administrator",
    "iloveyou1234",
    "aaaaaaaaaaaa",
    "111111111111",
    "000000000000",
    "abcdefghijkl",
    "abc123abc123",
    "welcome12345",
    "letmein12345",
    "football1234",
    "baseball1234",
    "superman1234",
    "princesa1234",
    "dragondragon",
    "monkey123456",
    "trustno1trustno1",
    "changeme1234",
}

_PALABRAS_SERVICIO = {"moonline", "moon line"}


def comprobar_politica(password: str, contexto: list[str | None]) -> list[str]:
    """Lista de incumplimientos; vacía si la contraseña es válida."""
    errores: list[str] = []
    p = password.lower()

    if len(password) < settings.PASSWORD_MIN_LENGTH:
        errores.append(f"La contraseña debe tener al menos {settings.PASSWORD_MIN_LENGTH} caracteres.")
    if len(password) > settings.PASSWORD_MAX_LENGTH:
        errores.append(f"La contraseña no puede superar {settings.PASSWORD_MAX_LENGTH} caracteres.")
    if errores:
        return errores

    if p in _COMUNES or len(set(p)) <= 2:
        errores.append("La contraseña es demasiado común o predecible.")

    palabras = _PALABRAS_SERVICIO | {c.lower() for c in contexto if c and len(c) >= 4}
    if any(palabra in p for palabra in palabras):
        errores.append("La contraseña no puede contener tu nombre de usuario, tu email ni el nombre del servicio.")

    if not errores and settings.PASSWORD_CHECK_PWNED and password_filtrada(password):
        errores.append("Esta contraseña aparece en filtraciones de datos conocidas. Elige otra.")

    return errores


def password_filtrada(password: str) -> bool:
    """Consulta Have I Been Pwned por k-anonimato (solo sale el prefijo del SHA-1). Si no responde, no bloquea."""
    sha1 = hashlib.sha1(normalizar_password(password), usedforsecurity=False).hexdigest().upper()
    prefijo, sufijo = sha1[:5], sha1[5:]
    try:
        r = httpx.get(
            f"https://api.pwnedpasswords.com/range/{prefijo}",
            headers={"Add-Padding": "true"},
            timeout=3.0,
        )
        r.raise_for_status()
    except httpx.HTTPError as e:
        logger.warning("No se pudo consultar Have I Been Pwned: %s", type(e).__name__)
        return False

    for linea in r.text.splitlines():
        resto, _, veces = linea.partition(":")
        if resto == sufijo and int(veces or 0) > 0:
            return True
    return False
