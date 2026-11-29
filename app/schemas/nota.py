from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# La columna TEXT de MySQL admite 65.535 bytes: 16.000 caracteres caben incluso en utf8mb4
Contenido = Annotated[str, StringConstraints(min_length=1, max_length=16_000)]


class NotaCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"contenido": "Comprar el regalo de cumpleaños de Marta", "id_asistente": 1}]}
    )

    contenido: Contenido
    id_asistente: int | None = None
    # Se ignora: el propietario es siempre el usuario del token
    id_usuario: int | None = Field(default=None, deprecated=True, exclude=True)


class NotaUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"contenido": "Regalo de Marta comprado"}]})

    contenido: Contenido


class NotaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_nota: int
    contenido: str | None
    id_asistente: int | None
    id_usuario: int
    fecha_creacion: datetime
    fecha_actualizacion: datetime
