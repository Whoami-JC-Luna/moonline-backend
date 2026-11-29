"""Ficheros subidos: lista blanca de tipos, comprobación del contenido real, tamaño
máximo y nombre aleatorio en disco. Solo se sirven a su propietario, a través de la API.
"""

import logging
import re
import unicodedata
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePath

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

logger = logging.getLogger("moonline.seguridad")

_CHUNK = 1024 * 1024

_ZIP = (b"PK\x03\x04",)
_OLE = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",)
_TEXTO = None  # se valida como UTF-8 sin bytes nulos

# extensión -> (tipo MIME con el que se sirve, firmas válidas)
TIPOS_PERMITIDOS: dict[str, tuple[str, tuple[bytes, ...] | None]] = {
    "pdf": ("application/pdf", (b"%PDF-",)),
    "png": ("image/png", (b"\x89PNG\r\n\x1a\n",)),
    "jpg": ("image/jpeg", (b"\xff\xd8\xff",)),
    "jpeg": ("image/jpeg", (b"\xff\xd8\xff",)),
    "gif": ("image/gif", (b"GIF87a", b"GIF89a")),
    "webp": ("image/webp", (b"RIFF",)),
    "txt": ("text/plain; charset=utf-8", _TEXTO),
    "md": ("text/plain; charset=utf-8", _TEXTO),  # se sirve como texto, nunca como HTML
    "csv": ("text/plain; charset=utf-8", _TEXTO),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", _ZIP),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", _ZIP),
    "pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", _ZIP),
    "odt": ("application/vnd.oasis.opendocument.text", _ZIP),
    "ods": ("application/vnd.oasis.opendocument.spreadsheet", _ZIP),
    "odp": ("application/vnd.oasis.opendocument.presentation", _ZIP),
    "doc": ("application/msword", _OLE),
    "xls": ("application/vnd.ms-excel", _OLE),
    "ppt": ("application/vnd.ms-powerpoint", _OLE),
}

# Tipos que el navegador puede mostrar sin ejecutar nada
_MOSTRABLES = {"pdf", "png", "jpg", "jpeg", "gif", "webp", "txt", "md", "csv"}


@dataclass
class ArchivoGuardado:
    ruta: str  # ruta relativa que se guarda en la BD
    titulo: str  # nombre original saneado, solo para mostrar
    tamano: int


def extension(nombre: str | None) -> str:
    sufijo = PurePath(nombre or "").suffix
    return sufijo[1:].lower() if sufijo else ""


def sanear_nombre(nombre: str | None) -> str:
    """Nombre seguro para mostrar: sin rutas, caracteres de control ni longitud excesiva."""
    nombre = unicodedata.normalize("NFC", nombre or "")
    nombre = re.split(r"[\\/]", nombre)[-1]  # quita cualquier componente de ruta (../, C:\...)
    nombre = re.sub(r"[\x00-\x1f\x7f<>:\"|?*]", "", nombre).strip(" .")
    if len(nombre) > 200:
        ext = extension(nombre)
        nombre = nombre[: 200 - len(ext) - 1] + "." + ext if ext else nombre[:200]
    return nombre or "documento"


def _rechazar(motivo: str, codigo: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    logger.warning("Fichero rechazado: %s", motivo)
    return HTTPException(status_code=codigo, detail=motivo)


def _contenido_valido(ext: str, cabecera: bytes) -> bool:
    firmas = TIPOS_PERMITIDOS[ext][1]
    if firmas is None:  # texto plano
        if b"\x00" in cabecera:
            return False
        try:
            cabecera.decode("utf-8")
        except UnicodeDecodeError as e:
            # Un carácter multibyte cortado al final del bloque no invalida el fichero
            return e.start >= len(cabecera) - 3
        return True
    if ext == "webp":
        return cabecera.startswith(b"RIFF") and cabecera[8:12] == b"WEBP"
    return cabecera.startswith(firmas)


def guardar_archivo(file: UploadFile) -> ArchivoGuardado:
    titulo = sanear_nombre(file.filename)
    ext = extension(titulo)
    if ext not in TIPOS_PERMITIDOS:
        raise _rechazar(f"Tipo de archivo no permitido (.{ext or 'sin extensión'})")

    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    nombre_disco = f"{uuid.uuid4().hex}.{ext}"
    destino = settings.UPLOAD_DIR / nombre_disco

    tamano = 0
    try:
        with destino.open("xb") as salida:
            while chunk := file.file.read(_CHUNK):
                if tamano == 0 and not _contenido_valido(ext, chunk[:4096]):
                    raise _rechazar(f"El contenido del archivo no corresponde a un .{ext}")
                tamano += len(chunk)
                if tamano > settings.upload_max_bytes:
                    raise _rechazar(
                        f"El archivo supera el máximo de {settings.UPLOAD_MAX_MB} MB",
                        status.HTTP_413_CONTENT_TOO_LARGE,
                    )
                salida.write(chunk)
        if tamano == 0:
            raise _rechazar("El archivo está vacío")
    except BaseException:
        destino.unlink(missing_ok=True)
        raise

    return ArchivoGuardado(ruta=f"uploads/{nombre_disco}", titulo=titulo, tamano=tamano)


def ruta_en_disco(ruta_bd: str | None) -> Path | None:
    """Fichero dentro de UPLOAD_DIR para la ruta de la BD, o None. Solo usa el nombre (evita path traversal)."""
    if not ruta_bd:
        return None
    base = settings.UPLOAD_DIR.resolve()
    ruta = (base / PurePath(ruta_bd).name).resolve()
    if not ruta.is_relative_to(base) or not ruta.is_file():
        return None
    return ruta


def tipo_para_servir(nombre: str) -> tuple[str, str]:
    """(tipo MIME, disposición) con los que se entrega un fichero."""
    ext = extension(nombre)
    if ext not in TIPOS_PERMITIDOS:  # ficheros antiguos sin extensión conocida
        return "application/octet-stream", "attachment"
    return TIPOS_PERMITIDOS[ext][0], "inline" if ext in _MOSTRABLES else "attachment"


def borrar_archivo(ruta_bd: str | None) -> None:
    ruta = ruta_en_disco(ruta_bd)
    if ruta:
        ruta.unlink(missing_ok=True)
