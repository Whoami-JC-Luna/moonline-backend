from datetime import datetime, time, timedelta
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

Titulo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Descripcion = Annotated[str, StringConstraints(max_length=2_000)]


class EventoCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "titulo": "Revisión médica",
                    "fecha": "2026-12-10T00:00:00",
                    "hora": "10:30",
                    "descripcion": "Centro de salud",
                }
            ]
        }
    )

    titulo: Titulo
    fecha: datetime
    id_asistente: int | None = None
    descripcion: Descripcion | None = None
    hora: time | None = None

    @field_validator("hora", "descripcion", mode="before")
    @classmethod
    def vacio_a_none(cls, v):
        return v or None


class EventoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_evento: int
    titulo: str | None
    fecha: datetime | None
    id_asistente: int | None
    id_usuario: int
    descripcion: str | None
    hora: str | None

    @field_validator("hora", mode="before")
    @classmethod
    def hora_a_texto(cls, v):
        """La columna TIME llega como time (o timedelta con PyMySQL sin el tipo de SQLAlchemy): HH:MM:SS."""
        if isinstance(v, time):
            return v.strftime("%H:%M:%S")
        if isinstance(v, timedelta):
            total = int(v.total_seconds())
            return f"{total // 3600:02}:{(total % 3600) // 60:02}:{total % 60:02}"
        return v
