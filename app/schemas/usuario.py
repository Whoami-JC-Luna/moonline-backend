from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

NombreUsuario = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_.-]+$")
]
TextoCorto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]

EDAD_MINIMA = 14  # LOPDGDD art. 7: edad mínima para consentir el tratamiento de datos en España


class UsuarioCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "nombre_usuario": "ana.garcia",
                    "nombre": "Ana",
                    "apellido": "García",
                    "email": "ana@ejemplo.com",
                    "password": "luna-llena-sobre-el-mar",
                    "fecha_nacimiento": "1998-04-12",
                }
            ]
        }
    )

    nombre_usuario: NombreUsuario = Field(description="Letras, números, punto, guion o guion bajo")
    nombre: TextoCorto
    apellido: TextoCorto
    email: Annotated[EmailStr, StringConstraints(max_length=100)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    fecha_nacimiento: date
    avatar_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
    biografia: Annotated[str, StringConstraints(max_length=500)] | None = None

    @field_validator("fecha_nacimiento")
    @classmethod
    def edad_valida(cls, v: date) -> date:
        hoy = date.today()
        edad = hoy.year - v.year - ((hoy.month, hoy.day) < (v.month, v.day))
        if v > hoy or edad > 120:
            raise ValueError("Fecha de nacimiento no válida")
        if edad < EDAD_MINIMA:
            raise ValueError(f"Debes tener al menos {EDAD_MINIMA} años para registrarte")
        return v

    @field_validator("avatar_url")
    @classmethod
    def url_segura(cls, v: str | None) -> str | None:
        if not v:
            return None
        # solo http(s): evita "javascript:..."
        if not v.lower().startswith(("https://", "http://")):
            raise ValueError("avatar_url debe empezar por http:// o https://")
        return v


class UsuarioLogin(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"email": "ana@ejemplo.com", "password": "luna-llena-sobre-el-mar"}]}
    )

    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    captcha_token: Annotated[str, StringConstraints(max_length=2048)] | None = Field(
        default=None, description="Token de Cloudflare Turnstile. Solo se exige si el login responde 403."
    )


class CambioPassword(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"password_actual": "luna-llena-sobre-el-mar", "password_nueva": "marea-alta-en-la-bahia"}]
        }
    )

    password_actual: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    password_nueva: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class UsuarioRegistrado(BaseModel):
    id: int
    nombre_usuario: str
    email: str
    mensaje: str


class UsuarioPerfil(BaseModel):
    """Lista blanca de campos: el hash y los campos internos nunca salen."""

    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    nombre_usuario: str | None
    nombre: str | None
    apellido: str | None
    email: str | None
    rol: str | None
    avatar_url: str | None
    biografia: str | None


class UsuarioResumen(BaseModel):
    id_usuario: int
    nombre_usuario: str | None
    email: str | None
    rol: str | None


class TokenAcceso(BaseModel):
    """El refresh token no va aquí: va en una cookie HttpOnly."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioResumen
