import logging

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario, comprobar_mismo_usuario, tarea_del_usuario
from app.models import Tarea
from app.schemas import Mensaje, TareaCreate, TareaOut, TareaUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tareas", tags=["Tareas"], responses=errores(401, 422))

# Columnas que no admiten NULL: un null explícito en el PATCH se ignora
_NO_NULABLES = {"titulo", "prioridad", "estado"}


@router.post("", response_model=TareaOut, summary="Crear una tarea", responses=errores(404))
def crear_tarea(tarea: TareaCreate, db: SesionBD, usuario: UsuarioActual):
    if tarea.id_asistente is not None:
        asistente_del_usuario(db, tarea.id_asistente, usuario)

    nueva = Tarea(**tarea.model_dump(), id_usuario=usuario.id_usuario)
    try:
        db.add(nueva)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al crear tarea")
        raise HTTPException(status_code=500, detail="Error interno al guardar la tarea.") from None
    db.refresh(nueva)
    return nueva


@router.get("/usuario/{id_usuario}", response_model=list[TareaOut], summary="Listar mis tareas", responses=errores(403))
def obtener_tareas_usuario(id_usuario: int, db: SesionBD, usuario: UsuarioActual):
    comprobar_mismo_usuario(id_usuario, usuario)
    return db.scalars(select(Tarea).where(Tarea.id_usuario == usuario.id_usuario)).all()


@router.patch("/{id_tarea}", response_model=TareaOut, summary="Actualizar una tarea", responses=errores(404))
def actualizar_tarea(
    id_tarea: int,
    cambios: TareaUpdate,
    db: SesionBD,
    usuario: UsuarioActual,
):
    """Solo se modifican los campos enviados."""
    tarea = tarea_del_usuario(db, id_tarea, usuario)

    for campo, valor in cambios.model_dump(exclude_unset=True).items():
        if valor is None and campo in _NO_NULABLES:
            continue
        setattr(tarea, campo, valor)

    db.commit()
    db.refresh(tarea)
    return tarea


@router.delete("/{id_tarea}", response_model=Mensaje, summary="Eliminar una tarea", responses=errores(404))
def eliminar_tarea(id_tarea: int, db: SesionBD, usuario: UsuarioActual):
    db.delete(tarea_del_usuario(db, id_tarea, usuario))
    db.commit()
    return {"mensaje": "Tarea eliminada"}
