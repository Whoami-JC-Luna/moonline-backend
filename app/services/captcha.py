"""Verificación de Cloudflare Turnstile. Si Cloudflare no responde se rechaza el login (fallo en cerrado)."""

import logging

import httpx
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger("moonline.seguridad")

_URL_VERIFICACION = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
_ACCION = "login"  # el widget del frontend debe configurarse con data-action="login"


def captcha_disponible() -> bool:
    return settings.TURNSTILE_SECRET_KEY is not None


def verificar_captcha(token: str | None, ip: str) -> bool:
    """True si Cloudflare valida el token para la acción de login."""
    if not token or settings.TURNSTILE_SECRET_KEY is None:
        return False
    try:
        r = httpx.post(
            _URL_VERIFICACION,
            data={"secret": settings.TURNSTILE_SECRET_KEY.get_secret_value(), "response": token, "remoteip": ip},
            timeout=5.0,
        )
        r.raise_for_status()
        resultado = r.json()
    except (httpx.HTTPError, ValueError) as e:
        logger.error("No se pudo verificar el CAPTCHA con Cloudflare: %s", type(e).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo completar la verificación de seguridad. Inténtalo de nuevo en unos segundos.",
        ) from None

    if not resultado.get("success"):
        logger.warning("CAPTCHA no válido ip=%s errores=%s", ip, resultado.get("error-codes"))
        return False
    if resultado.get("action") not in (None, "", _ACCION):
        logger.warning("CAPTCHA de otra acción ip=%s accion=%s", ip, resultado.get("action"))
        return False
    return True
