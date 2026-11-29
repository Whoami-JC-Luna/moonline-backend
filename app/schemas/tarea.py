from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Titulo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Descripcion = Annotated[str, StringConstraints(max_length=2_000)]
Prioridad = Literal["baja", "media", "alta"]
Estado = Literal["pendiente", "en_progreso", "completada"]


class TareaCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "titulo": "Preparar la presentación",
                    "prioridad": "alta",
                    "fecha_limite": "2026-12-15",
                    "id_asistente": 1,
                }
            ]
        }
    )

    titulo: Titulo
    descripcion: Descripcion | None = None
    prioridad: Prioridad = "media"
    fecha_limite: date | None = None
    estado: Estado = "pendiente"
    id_asistente: int | None = None
    # Se ignora: el propietario es siempre el usuario del token
    id_usuario: int | None = Field(default=None, deprecated=True, exclude=True)


class TareaUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"estado": "completada"}]})

    titulo: Titulo | None = None
    descripcion: Descripcion | None = None
    prioridad: Prioridad | None = None
    fecha_limite: date | None = None
    estado: Estado | None = None


class TareaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_tarea: int
    titulo: str
    descripcion: str | None
    prioridad: str
    fecha_limite: date | None
    estado: str
    id_usuario: int
    id_asistente: int | None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
