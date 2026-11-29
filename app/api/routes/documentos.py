import logging
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario, comprobar_mismo_usuario, documento_del_usuario
from app.core.config import settings
from app.core.rate_limit import limiter
from app.models import Asistente, Documento
from app.models.base import ahora_utc
from app.schemas import DocumentoOut, Mensaje
from app.services import almacenamiento

router = APIRouter(prefix="/documentos", tags=["Documentos"], responses=errores(401, 422))
logger = logging.getLogger("moonline.seguridad")


@router.get(
    "/usuario/{id_usuario}", response_model=list[DocumentoOut], summary="Listar mis documentos", responses=errores(403)
)
def documentos_por_usuario(id_usuario: int, db: SesionBD, usuario: UsuarioActual):
    comprobar_mismo_usuario(id_usuario, usuario)
    return db.scalars(
        select(Documento)
        .join(Asistente, Documento.id_asistente == Asistente.id_asistente)
        .where(Asistente.id_usuario == usuario.id_usuario)
    ).all()


@router.get(
    "/asistente/{id_asistente}",
    response_model=list[DocumentoOut],
    summary="Listar los documentos de un asistente",
    responses=errores(404),
)
def obtener_documentos_por_asistente(id_asistente: int, db: SesionBD, usuario: UsuarioActual):
    asistente_del_usuario(db, id_asistente, usuario)
    return db.scalars(select(Documento).where(Documento.id_asistente == id_asistente)).all()


@router.post("/subir", response_model=DocumentoOut, summary="Subir un documento", responses=errores(400, 404, 413, 429))
@limiter.limit(settings.RATE_LIMIT_SUBIDA)
def subir_documento(
    request: Request,
    file: Annotated[UploadFile, File()],
    id_asistente: Annotated[int, Form()],
    db: SesionBD,
    usuario: UsuarioActual,
):
    """Tipos admitidos: PDF, imágenes, texto, Markdown, CSV y documentos de Office/LibreOffice.
    Se comprueba el contenido real del fichero, no solo la extensión. Máximo 10 MB.
    """
    asistente_del_usuario(db, id_asistente, usuario)  # antes de escribir en disco

    guardado = almacenamiento.guardar_archivo(file)
    nuevo_doc = Documento(
        titulo=guardado.titulo,
        ruta=guardado.ruta,
        id_asistente=id_asistente,
        tamano=guardado.tamano,
        fecha_subida=ahora_utc(),
    )
    try:
        db.add(nuevo_doc)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        almacenamiento.borrar_archivo(guardado.ruta)
        raise
    db.refresh(nuevo_doc)
    logger.info("Documento subido usuario=%s documento=%s", usuario.id_usuario, nuevo_doc.id_documento)
    return nuevo_doc


@router.get(
    "/{id_documento}/archivo", response_class=FileResponse, summary="Descargar un documento", responses=errores(404)
)
def descargar_documento(id_documento: int, db: SesionBD, usuario: UsuarioActual):
    documento = documento_del_usuario(db, id_documento, usuario)
    ruta = almacenamiento.ruta_en_disco(documento.ruta)
    if ruta is None:
        raise HTTPException(status_code=404, detail="Archivo no disponible")

    tipo, disposicion = almacenamiento.tipo_para_servir(documento.titulo or ruta.name)
    return FileResponse(
        ruta,
        media_type=tipo,
        filename=documento.titulo or ruta.name,
        content_disposition_type=disposicion,
        headers={"Cache-Control": "private, no-store"},
    )


@router.delete("/{id_documento}", response_model=Mensaje, summary="Eliminar un documento", responses=errores(404))
def eliminar_documento(id_documento: int, db: SesionBD, usuario: UsuarioActual):
    documento = documento_del_usuario(db, id_documento, usuario)
    ruta = documento.ruta
    db.delete(documento)
    db.commit()
    almacenamiento.borrar_archivo(ruta)
    return {"mensaje": "Documento eliminado correctamente"}
