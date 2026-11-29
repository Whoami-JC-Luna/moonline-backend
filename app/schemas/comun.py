from pydantic import BaseModel, Field


class Mensaje(BaseModel):
    mensaje: str


class MensajeSesiones(Mensaje):
    sesiones_cerradas: int


class ErrorRespuesta(BaseModel):
    detail: str


class CampoError(BaseModel):
    campo: str
    mensaje: str


class ErrorValidacion(BaseModel):
    detail: str = Field(examples=["email: value is not a valid email address"])
    errores: list[CampoError]


class Estado(BaseModel):
    nombre: str
    version: str
    estado: str
