from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NombreAsistente = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# Limita coste y superficie de inyección de instrucciones
PromptPersonalidad = Annotated[str, StringConstraints(max_length=2_000)]


class AsistenteCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"nombre": "Asistente de estudios"}]})

    nombre: NombreAsistente
    # Se ignora: el propietario es siempre el usuario del token
    id_usuario: int | None = Field(default=None, deprecated=True, exclude=True)


class AsistenteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_asistente: int
    nombre: str
    id_usuario: int


class ConfiguracionAsistenteCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id_asistente": 1,
                    "prompt_personalidad": "Eres un asistente organizado y directo. Responde en español.",
                }
            ]
        }
    )

    prompt_personalidad: PromptPersonalidad | None
    id_asistente: int


class ConfigResumen(BaseModel):
    id_config: int | None = None
    prompt_personalidad: str | None = None


class AsistenteConConfig(AsistenteOut):
    config: ConfigResumen


class ConfiguracionAsistenteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_config: int
    prompt_personalidad: str | None
    id_asistente: int
