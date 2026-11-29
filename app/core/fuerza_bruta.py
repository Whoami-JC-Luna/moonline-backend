"""Límite de intentos de login sin bloquear cuentas.

Dos contadores en memoria:
- email + IP: espera creciente tras varios fallos. Solo afecta a quien falla.
- email desde cualquier IP: superado el umbral se exige CAPTCHA en lugar de bloquear,
  para que nadie pueda dejar fuera al dueño de la cuenta fallando a propósito.
"""

import hashlib
import math
import threading
import time
from collections import deque

from app.core.config import settings

_por_pareja: dict[str, deque[float]] = {}
_por_cuenta: dict[str, deque[float]] = {}
_lock = threading.Lock()
_operaciones = 0
_BARRIDO_CADA = 1_000  # cada cuántos fallos se eliminan las entradas caducadas


def _hash(*partes: str) -> str:
    # emails e IP no se guardan en claro
    return hashlib.sha256("|".join(partes).encode()).hexdigest()


def _clave_pareja(email: str, ip: str) -> str:
    return _hash("pareja", email.strip().lower(), ip)


def _clave_cuenta(email: str) -> str:
    return _hash("cuenta", email.strip().lower())


def _purgar(cola: deque[float], ahora: float, ventana_min: int) -> None:
    while cola and ahora - cola[0] > ventana_min * 60:
        cola.popleft()


def _espera(fallos: int) -> float:
    """Segundos de espera tras `fallos` fallos: 0 por debajo del límite, luego 60, 120, 240..."""
    if fallos < settings.LOGIN_MAX_INTENTOS:
        return 0
    return float(min(60 * 2 ** (fallos - settings.LOGIN_MAX_INTENTOS), settings.LOGIN_ESPERA_MAX_MINUTOS * 60))


def segundos_de_espera(email: str, ip: str) -> int:
    with _lock:
        cola = _por_pareja.get(_clave_pareja(email, ip))
        if not cola:
            return 0
        ahora = time.monotonic()
        _purgar(cola, ahora, settings.LOGIN_VENTANA_MINUTOS)
        if not cola:
            return 0
        return max(0, math.ceil(cola[-1] + _espera(len(cola)) - ahora))


def requiere_captcha(email: str) -> bool:
    with _lock:
        cola = _por_cuenta.get(_clave_cuenta(email))
        if not cola:
            return False
        _purgar(cola, time.monotonic(), settings.LOGIN_VENTANA_CAPTCHA_MINUTOS)
        return len(cola) >= settings.LOGIN_UMBRAL_CAPTCHA


def registrar_fallo(email: str, ip: str) -> None:
    global _operaciones
    with _lock:
        ahora = time.monotonic()
        for almacen, clave, ventana in (
            (_por_pareja, _clave_pareja(email, ip), settings.LOGIN_VENTANA_MINUTOS),
            (_por_cuenta, _clave_cuenta(email), settings.LOGIN_VENTANA_CAPTCHA_MINUTOS),
        ):
            cola = almacen.setdefault(clave, deque())
            _purgar(cola, ahora, ventana)
            cola.append(ahora)

        _operaciones += 1
        if _operaciones % _BARRIDO_CADA == 0:
            _barrer(ahora)


def registrar_exito(email: str, ip: str) -> None:
    """Borra los fallos de esta IP. El contador por email se mantiene: un ataque en curso sigue con CAPTCHA."""
    with _lock:
        _por_pareja.pop(_clave_pareja(email, ip), None)


def _barrer(ahora: float) -> None:
    for almacen, ventana in (
        (_por_pareja, settings.LOGIN_VENTANA_MINUTOS),
        (_por_cuenta, settings.LOGIN_VENTANA_CAPTCHA_MINUTOS),
    ):
        for clave in list(almacen):
            _purgar(almacen[clave], ahora, ventana)
            if not almacen[clave]:
                del almacen[clave]


def reiniciar() -> None:
    """Solo para tests."""
    with _lock:
        _por_pareja.clear()
        _por_cuenta.clear()
