"""Textos y respuestas de error compartidos de la documentación OpenAPI."""

from typing import Any

from app.schemas.comun import ErrorRespuesta, ErrorValidacion

DESCRIPCION = """
API REST de **MoonLine**: asistentes virtuales con IA que conocen las notas, tareas,
eventos y documentos de cada usuario.

## Cómo funciona la sesión

1. `POST /login` devuelve un **token de acceso** (JWT, 15 minutos) y deja un **refresh token**
   en una cookie `HttpOnly` limitada a `/auth/refresh`.
2. El token de acceso se envía en cada petición: `Authorization: Bearer <token>`.
3. Cuando caduca, `POST /auth/refresh` entrega uno nuevo y rota la cookie. Cada refresh token
   sirve una sola vez: reutilizar uno ya usado cierra la sesión.
4. `POST /auth/logout` invalida la sesión al momento, aunque el token no haya caducado.

En Swagger (`/docs`), el botón **Authorize** inicia sesión con el email (en *username*) y la contraseña.

## Errores

Todas las respuestas de error tienen la forma `{"detail": "mensaje legible"}`. Los errores de
validación (422) añaden `errores` con el detalle por campo.

Cada usuario solo ve sus propios datos: un recurso de otro usuario responde **404**, como si no
existiera.

## Límites

Límite de peticiones por IP (más estricto en login, registro, chat y subidas), espera creciente
tras varios logins fallidos y CAPTCHA si una cuenta recibe un ataque distribuido. El chat tiene
además una cuota diaria y mensual de tokens por usuario.
"""

ETIQUETAS = [
    {"name": "Autenticación", "description": "Inicio y cierre de sesión, renovación del token de acceso."},
    {"name": "Usuarios", "description": "Registro, perfil y cambio de contraseña."},
    {"name": "Asistentes", "description": "Asistentes virtuales del usuario y la personalidad de su IA."},
    {"name": "Tareas", "description": "Tareas con prioridad, estado y fecha límite."},
    {"name": "Notas", "description": "Notas de texto, opcionalmente asociadas a un asistente."},
    {"name": "Eventos", "description": "Eventos de calendario, opcionalmente asociados a un asistente."},
    {"name": "Documentos", "description": "Subida y descarga privada de ficheros."},
    {"name": "Chat IA", "description": "Conversación con la IA de un asistente."},
    {"name": "Estado", "description": "Comprobación de que la API está en marcha."},
]

_ERRORES: dict[int, tuple[str, str]] = {
    400: ("Petición no válida", "Email o contraseña incorrectos"),
    401: ("No autenticado o sesión caducada", "No autenticado o sesión caducada"),
    403: ("Sin permiso", "No tienes permiso para ver estos datos"),
    404: ("No existe o pertenece a otro usuario", "Nota no encontrado"),
    409: ("Conflicto con el estado actual", "El asistente ya tiene configuración"),
    413: ("Fichero demasiado grande", "El archivo supera el máximo de 10 MB"),
    429: ("Demasiadas peticiones o cuota agotada", "Demasiadas peticiones. Espera un momento y vuelve a intentarlo."),
    502: ("El proveedor de IA no respondió", "No se pudo generar la respuesta. Inténtalo de nuevo."),
    503: ("Servicio externo no disponible", "No se pudo completar la verificación de seguridad."),
}


def errores(*codigos: int) -> dict[int | str, dict[str, Any]]:
    """Respuestas de error para el parámetro `responses` de una ruta o router."""
    respuestas: dict[int | str, dict[str, Any]] = {}
    for codigo in codigos:
        if codigo == 422:
            respuestas[422] = {"model": ErrorValidacion, "description": "Datos no válidos"}
            continue
        descripcion, ejemplo = _ERRORES[codigo]
        respuestas[codigo] = {
            "model": ErrorRespuesta,
            "description": descripcion,
            "content": {"application/json": {"example": {"detail": ejemplo}}},
        }
    return respuestas
