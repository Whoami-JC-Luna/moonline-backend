from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Raíz del proyecto
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "MoonLine API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "production"] = "development"
    DOCS_ENABLED: bool = True

    # Base de datos
    DATABASE_URL: str
    DB_ECHO: bool = False

    # JWT (token de acceso)
    JWT_SECRET: str = Field(min_length=32)
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    JWT_EXPIRE_MINUTES: int = 15
    JWT_ISSUER: str = "moonline-api"
    JWT_AUDIENCE: str = "moonline-frontend"

    # Sesiones y refresh token
    REFRESH_EXPIRE_DIAS: int = 14  # inactividad máxima
    SESION_MAX_DIAS: int = 30  # duración máxima aunque se use
    REFRESH_COOKIE_NAME: str = "moonline_refresh"
    COOKIE_SECURE: bool = True  # solo por HTTPS (los navegadores aceptan también http://localhost)

    # Política de contraseñas
    PASSWORD_MIN_LENGTH: int = 15  # NIST SP 800-63B-4 cuando la contraseña es el único factor
    PASSWORD_MAX_LENGTH: int = 64
    PASSWORD_CHECK_PWNED: bool = True  # Have I Been Pwned

    # Fuerza bruta en el login
    # Por email + IP: espera creciente (1, 2, 4... min) tras LOGIN_MAX_INTENTOS fallos
    LOGIN_MAX_INTENTOS: int = 5
    LOGIN_VENTANA_MINUTOS: int = 15
    LOGIN_ESPERA_MAX_MINUTOS: int = 15
    # Por email desde cualquier IP: superado el umbral se exige CAPTCHA (la cuenta nunca se bloquea)
    LOGIN_UMBRAL_CAPTCHA: int = 10
    LOGIN_VENTANA_CAPTCHA_MINUTOS: int = 60

    # CAPTCHA (Cloudflare Turnstile)
    # Sin clave no se exige CAPTCHA
    TURNSTILE_SECRET_KEY: SecretStr | None = None

    # Límite de peticiones por IP
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "120/minute"
    RATE_LIMIT_LOGIN: str = "10/minute"
    RATE_LIMIT_REFRESH: str = "30/minute"
    RATE_LIMIT_CAMBIO_PASSWORD: str = "5/hour"
    RATE_LIMIT_REGISTRO: str = "5/hour"
    RATE_LIMIT_CHAT: str = "20/minute"
    RATE_LIMIT_SUBIDA: str = "20/hour"

    # CORS: orígenes del frontend (lista JSON en el .env)
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]  # Vite

    # Ficheros subidos
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    UPLOAD_MAX_MB: int = 10

    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4.1-mini"
    OPENAI_TEMPERATURE: float = 0.6
    OPENAI_MAX_TOKENS: int = 400

    # Chat y control de costes
    MAX_MENSAJES_HISTORIAL: int = 20
    MAX_CARACTERES_MENSAJE: int = 4_000
    LIMITE_TOKENS_DIARIO: int = 20_000
    LIMITE_TOKENS_MENSUAL: int = 200_000

    @field_validator("CORS_ORIGINS")
    @classmethod
    def sin_comodin_cors(cls, v: list[str]) -> list[str]:
        if "*" in v:
            raise ValueError("CORS_ORIGINS no puede contener '*': indica los orígenes concretos del frontend")
        return v

    @property
    def upload_max_bytes(self) -> int:
        return self.UPLOAD_MAX_MB * 1024 * 1024


settings = Settings()
