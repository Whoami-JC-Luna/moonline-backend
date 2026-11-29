import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api import api_router
from app.api.documentacion import DESCRIPCION, ETIQUETAS
from app.core.config import settings
from app.core.logging_config import configurar_logging
from app.core.rate_limit import limiter
from app.schemas.comun import Estado

configurar_logging()
logger = logging.getLogger("moonline.seguridad")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=DESCRIPCION,
    openapi_tags=ETIQUETAS,
    generate_unique_id_function=lambda ruta: ruta.name,
    swagger_ui_parameters={"persistAuthorization": True},
    docs_url="/docs" if settings.DOCS_ENABLED else None,
    redoc_url="/redoc" if settings.DOCS_ENABLED else None,
    openapi_url="/openapi.json" if settings.DOCS_ENABLED else None,
)
app.state.limiter = limiter


@app.exception_handler(RequestValidationError)
async def error_validacion(request: Request, exc: RequestValidationError):
    errores = [
        {
            "campo": ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path")),
            "mensaje": str(e["msg"]).removeprefix("Value error, "),
        }
        for e in exc.errors()
    ]
    resumen = "; ".join(f"{e['campo']}: {e['mensaje']}" if e["campo"] else e["mensaje"] for e in errores)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": resumen or "Datos no válidos", "errores": errores},
    )


@app.exception_handler(RateLimitExceeded)
async def limite_superado(request: Request, exc: RateLimitExceeded):
    logger.warning(
        "Límite de peticiones superado ip=%s ruta=%s", request.client.host if request.client else "-", request.url.path
    )
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Demasiadas peticiones. Espera un momento y vuelve a intentarlo."},
        headers={"Retry-After": "60"},
    )


@app.exception_handler(Exception)
async def error_no_controlado(request: Request, exc: Exception):
    logging.getLogger("moonline").exception("Error no controlado en %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})


# El último middleware añadido es el primero en ejecutarse
_RUTAS_DOCS = ("/docs", "/redoc", "/openapi.json")
_MAX_CUERPO = settings.upload_max_bytes + 1024 * 1024  # margen para los campos del formulario


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    """Rechaza cuerpos demasiado grandes y añade las cabeceras de seguridad."""
    longitud = request.headers.get("content-length")
    if longitud and longitud.isdigit() and int(longitud) > _MAX_CUERPO:
        return JSONResponse(status_code=413, content={"detail": "La petición es demasiado grande"})

    response = await call_next(request)
    h = response.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "DENY")
    h.setdefault("Referrer-Policy", "no-referrer")
    h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    h.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    if not request.url.path.startswith(_RUTAS_DOCS):  # Swagger UI necesita cargar sus scripts
        h.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        h.setdefault("Cache-Control", "no-store")
    if settings.ENVIRONMENT == "production":
        h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


app.add_middleware(SlowAPIMiddleware)

# allow_credentials: el navegador debe poder enviar la cookie del refresh token a /auth/refresh
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Disposition"],
    max_age=600,
)

app.include_router(api_router)


@app.get("/", tags=["Estado"], response_model=Estado, summary="Estado de la API")
def estado():
    """Comprueba que la API está en marcha."""
    return {"nombre": settings.PROJECT_NAME, "version": settings.VERSION, "estado": "ok"}
