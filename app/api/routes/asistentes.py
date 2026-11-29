from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario, comprobar_mismo_usuario
from app.models import Asistente, ConfiguracionAsistente
from app.schemas import (
    AsistenteConConfig,
    AsistenteCreate,
    AsistenteOut,
    ConfigResumen,
    ConfiguracionAsistenteCreate,
    ConfiguracionAsistenteOut,
    Mensaje,
)

router = APIRouter(tags=["Asistentes"], responses=errores(401, 422))


@router.post("/asistentes", response_model=AsistenteOut, summary="Crear un asistente")
def crear_asistente(asistente: AsistenteCreate, db: SesionBD, usuario: UsuarioActual):
    nuevo = Asistente(nombre=asistente.nombre, id_usuario=usuario.id_usuario)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.post(
    "/configuracion-asistente",
    response_model=ConfiguracionAsistenteOut,
    summary="Configurar la personalidad de un asistente",
    responses=errores(404, 409),
)
def crear_configuracion(config: ConfiguracionAsistenteCreate, db: SesionBD, usuario: UsuarioActual):
    """Define la personalidad (estilo de interacción) de la IA de un asistente."""
    asistente_del_usuario(db, config.id_asistente, usuario)

    if db.scalars(select(ConfiguracionAsistente).filter_by(id_asistente=config.id_asistente)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El asistente ya tiene configuración")

    nueva = ConfiguracionAsistente(**config.model_dump())
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


@router.get(
    "/asistentes/usuario/{id_usuario}",
    response_model=list[AsistenteOut],
    summary="Listar mis asistentes",
    responses=errores(403),
)
def listar_asistentes_usuario(id_usuario: int, db: SesionBD, usuario: UsuarioActual):
    comprobar_mismo_usuario(id_usuario, usuario)
    return db.scalars(select(Asistente).where(Asistente.id_usuario == usuario.id_usuario)).all()


@router.get(
    "/asistentes/usuario/{id_usuario}/con-config",
    response_model=list[AsistenteConConfig],
    summary="Listar mis asistentes con su configuración",
    responses=errores(403),
)
def obtener_asistentes_con_config(id_usuario: int, db: SesionBD, usuario: UsuarioActual):
    comprobar_mismo_usuario(id_usuario, usuario)
    asistentes = db.scalars(
        select(Asistente).options(joinedload(Asistente.configuracion)).where(Asistente.id_usuario == usuario.id_usuario)
    ).all()
    return [
        AsistenteConConfig(
            **AsistenteOut.model_validate(a).model_dump(),
            config=ConfigResumen.model_validate(a.configuracion, from_attributes=True)
            if a.configuracion
            else ConfigResumen(),
        )
        for a in asistentes
    ]


@router.delete(
    "/asistentes/{id_asistente}", response_model=Mensaje, summary="Eliminar un asistente", responses=errores(404)
)
def eliminar_asistente(id_asistente: int, db: SesionBD, usuario: UsuarioActual):
    asistente = asistente_del_usuario(db, id_asistente, usuario)

    config = db.scalars(
        select(ConfiguracionAsistente).where(ConfiguracionAsistente.id_asistente == id_asistente)
    ).first()
    if config:
        db.delete(config)

    db.delete(asistente)
    db.commit()
    return {"mensaje": "Asistente eliminado correctamente"}
