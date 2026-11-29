"""Autorización por propietario. Un recurso ajeno responde 404 para no revelar que existe."""

import logging

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Asistente, Documento, Evento, Nota, Tarea, Usuario

logger = logging.getLogger("moonline.seguridad")


def _no_encontrado(recurso: str, id_recurso: int, usuario: Usuario) -> HTTPException:
    logger.warning("Acceso denegado usuario=%s recurso=%s id=%s", usuario.id_usuario, recurso, id_recurso)
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{recurso} no encontrado")


def comprobar_mismo_usuario(id_usuario: int, usuario: Usuario) -> None:
    if id_usuario != usuario.id_usuario:
        logger.warning("Acceso denegado usuario=%s intentó leer datos de usuario=%s", usuario.id_usuario, id_usuario)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permiso para ver estos datos")


def asistente_del_usuario(db: Session, id_asistente: int, usuario: Usuario) -> Asistente:
    asistente = db.scalars(
        select(Asistente).where(Asistente.id_asistente == id_asistente, Asistente.id_usuario == usuario.id_usuario)
    ).first()
    if not asistente:
        raise _no_encontrado("Asistente", id_asistente, usuario)
    return asistente


def tarea_del_usuario(db: Session, id_tarea: int, usuario: Usuario) -> Tarea:
    tarea = db.scalars(select(Tarea).where(Tarea.id_tarea == id_tarea, Tarea.id_usuario == usuario.id_usuario)).first()
    if not tarea:
        raise _no_encontrado("Tarea", id_tarea, usuario)
    return tarea


def nota_del_usuario(db: Session, id_nota: int, usuario: Usuario) -> Nota:
    nota = db.scalars(select(Nota).where(Nota.id_nota == id_nota, Nota.id_usuario == usuario.id_usuario)).first()
    if not nota:
        raise _no_encontrado("Nota", id_nota, usuario)
    return nota


def evento_del_usuario(db: Session, id_evento: int, usuario: Usuario) -> Evento:
    evento = db.scalars(
        select(Evento).where(Evento.id_evento == id_evento, Evento.id_usuario == usuario.id_usuario)
    ).first()
    if not evento:
        raise _no_encontrado("Evento", id_evento, usuario)
    return evento


def documento_del_usuario(db: Session, id_documento: int, usuario: Usuario) -> Documento:
    documento = db.scalars(
        select(Documento)
        .join(Asistente, Documento.id_asistente == Asistente.id_asistente)
        .where(Documento.id_documento == id_documento, Asistente.id_usuario == usuario.id_usuario)
    ).first()
    if not documento:
        raise _no_encontrado("Documento", id_documento, usuario)
    return documento
