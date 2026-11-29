from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.config import settings


class MensajeEntrada(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"mensaje": "¿Qué tareas tengo pendientes esta semana?", "primer_mensaje": False}]
        }
    )

    # Limita el coste por petición
    mensaje: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=settings.MAX_CARACTERES_MENSAJE)
    ]
    primer_mensaje: bool = Field(
        default=False, description="true en el primer mensaje: añade la personalidad del asistente."
    )


class RespuestaChat(BaseModel):
    respuesta: str
