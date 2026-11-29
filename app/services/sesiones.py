"""Sesiones: creación, rotación del refresh token con detección de reutilización y revocación."""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import CursorResult, delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import crear_token_jwt, generar_refresh_token, hash_refresh_token
from app.models import RefreshToken, Sesion, Usuario
from app.models.base import ahora_utc

logger = logging.getLogger("moonline.seguridad")


class RefreshInvalido(Exception):
    """El refresh token no existe, ha caducado, está revocado o se ha reutilizado."""


@dataclass
class Tokens:
    access_token: str
    refresh_token: str
    usuario: Usuario


_ahora = ahora_utc


def _nuevo_refresh(db: Session, sesion: Sesion, ahora: datetime) -> str:
    token, token_hash = generar_refresh_token()
    expira = min(ahora + timedelta(days=settings.REFRESH_EXPIRE_DIAS), sesion.expira_max)
    db.add(RefreshToken(sesion=sesion, token_hash=token_hash, creado=ahora, expira=expira))
    return token


def crear_sesion(db: Session, usuario: Usuario) -> Tokens:
    ahora = _ahora()
    _purgar_caducadas(db, usuario.id_usuario, ahora)
    sesion = Sesion(
        id_sesion=uuid.uuid4().hex,
        id_usuario=usuario.id_usuario,
        creada=ahora,
        ultimo_uso=ahora,
        expira_max=ahora + timedelta(days=settings.SESION_MAX_DIAS),
    )
    db.add(sesion)
    refresh = _nuevo_refresh(db, sesion, ahora)
    db.commit()
    return Tokens(crear_token_jwt(usuario.id_usuario, usuario.rol, sesion.id_sesion), refresh, usuario)


def rotar(db: Session, refresh_token: str) -> Tokens:
    """Canjea un refresh token por un token de acceso y un refresh token nuevos."""
    ahora = _ahora()
    actual = db.scalars(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(refresh_token))
    ).first()
    if actual is None:
        raise RefreshInvalido
    sesion = db.get(Sesion, actual.id_sesion)
    if sesion is None or sesion.revocada_en is not None:
        raise RefreshInvalido

    if actual.usado_en is not None:
        _revocar_por_reutilizacion(db, sesion, ahora)
    if actual.expira <= ahora or sesion.expira_max <= ahora:
        raise RefreshInvalido

    # Marcado atómico: si dos peticiones canjean el mismo token a la vez, solo una gana
    marcado: CursorResult[Any] = db.execute(  # type: ignore[assignment]
        update(RefreshToken)
        .where(RefreshToken.id_refresh == actual.id_refresh, RefreshToken.usado_en.is_(None))
        .values(usado_en=ahora)
    )
    if marcado.rowcount != 1:
        db.rollback()
        _revocar_por_reutilizacion(db, sesion, ahora)

    usuario = db.get(Usuario, sesion.id_usuario)
    if usuario is None:
        db.rollback()
        raise RefreshInvalido

    sesion.ultimo_uso = ahora
    nuevo = _nuevo_refresh(db, sesion, ahora)
    db.commit()
    return Tokens(crear_token_jwt(usuario.id_usuario, usuario.rol, sesion.id_sesion), nuevo, usuario)


def _revocar_por_reutilizacion(db: Session, sesion: Sesion, ahora: datetime) -> None:
    sesion.revocada_en = ahora
    db.commit()
    logger.warning(
        "Refresh token reutilizado: posible robo, sesión revocada usuario=%s sesion=%s",
        sesion.id_usuario,
        sesion.id_sesion[:8],
    )
    raise RefreshInvalido


def sesion_activa(db: Session, id_sesion: str, id_usuario: int) -> bool:
    sesion = db.get(Sesion, id_sesion)
    return (
        sesion is not None
        and sesion.id_usuario == id_usuario
        and sesion.revocada_en is None
        and sesion.expira_max > _ahora()
    )


def revocar_sesion(db: Session, id_sesion: str) -> None:
    db.execute(
        update(Sesion).where(Sesion.id_sesion == id_sesion, Sesion.revocada_en.is_(None)).values(revocada_en=_ahora())
    )
    db.commit()


def revocar_todas(db: Session, id_usuario: int, excepto: str | None = None) -> int:
    """Revoca todas las sesiones del usuario (menos `excepto`, si se indica). Devuelve cuántas."""
    consulta = update(Sesion).where(Sesion.id_usuario == id_usuario, Sesion.revocada_en.is_(None))
    if excepto:
        consulta = consulta.where(Sesion.id_sesion != excepto)
    resultado: CursorResult[Any] = db.execute(consulta.values(revocada_en=_ahora()))  # type: ignore[assignment]
    revocadas = resultado.rowcount
    db.commit()
    return revocadas


def _purgar_caducadas(db: Session, id_usuario: int, ahora: datetime) -> None:
    """Borra las sesiones terminadas del usuario. Las revocadas se conservan un día para investigar."""
    limite = ahora - timedelta(days=1)
    terminadas = [
        s
        for s in db.scalars(
            select(Sesion.id_sesion).where(
                Sesion.id_usuario == id_usuario,
                (Sesion.expira_max < ahora) | (Sesion.revocada_en < limite),
            )
        )
    ]
    if terminadas:
        db.execute(delete(RefreshToken).where(RefreshToken.id_sesion.in_(terminadas)))
        db.execute(delete(Sesion).where(Sesion.id_sesion.in_(terminadas)))
