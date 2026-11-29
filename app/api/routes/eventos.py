from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario, comprobar_mismo_usuario, evento_del_usuario
from app.models import Evento
from app.schemas import EventoCreate, EventoOut, Mensaje

router = APIRouter(prefix="/eventos", tags=["Eventos"], responses=errores(401, 422))


@router.get(
    "/asistente/{id_asistente}",
    response_model=list[EventoOut],
    summary="Listar los eventos de un asistente",
    responses=errores(404),
)
def obtener_eventos_asistente(id_asistente: int, db: SesionBD, usuario: UsuarioActual):
    asistente_del_usuario(db, id_asistente, usuario)
    return db.scalars(select(Evento).where(Evento.id_asistente == id_asistente)).all()


@router.get(
    "/usuario/{id_usuario}", response_model=list[EventoOut], summary="Listar mis eventos", responses=errores(403)
)
def obtener_eventos_usuario(id_usuario: int, db: SesionBD, usuario: UsuarioActual):
    """Todos los eventos del usuario, tengan asistente o no."""
    comprobar_mismo_usuario(id_usuario, usuario)
    return db.scalars(select(Evento).where(Evento.id_usuario == usuario.id_usuario)).all()


@router.post("", response_model=EventoOut, summary="Crear un evento", responses=errores(404))
def crear_evento(evento: EventoCreate, db: SesionBD, usuario: UsuarioActual):
    if evento.id_asistente is not None:
        asistente_del_usuario(db, evento.id_asistente, usuario)

    nuevo_evento = Evento(
        titulo=evento.titulo,
        fecha=evento.fecha,
        id_asistente=evento.id_asistente,
        id_usuario=usuario.id_usuario,
        descripcion=evento.descripcion,
        hora=evento.hora,
    )
    db.add(nuevo_evento)
    db.commit()
    db.refresh(nuevo_evento)
    return nuevo_evento


@router.delete("/{id_evento}", response_model=Mensaje, summary="Eliminar un evento", responses=errores(404))
def eliminar_evento(id_evento: int, db: SesionBD, usuario: UsuarioActual):
    db.delete(evento_del_usuario(db, id_evento, usuario))
    db.commit()
    return {"mensaje": "Evento eliminado"}
