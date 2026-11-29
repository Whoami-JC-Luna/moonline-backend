from fastapi import APIRouter, Request

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario
from app.core.config import settings
from app.core.rate_limit import limiter
from app.schemas import MensajeEntrada, RespuestaChat
from app.services.chat_ia import generar_respuesta

router = APIRouter(prefix="/api/chat", tags=["Chat IA"], responses=errores(401, 422))


@router.post(
    "/{id_asistente}",
    response_model=RespuestaChat,
    summary="Enviar un mensaje al asistente",
    responses=errores(404, 429, 502),
)
@limiter.limit(settings.RATE_LIMIT_CHAT)
def chatear_con_ia(
    request: Request,
    id_asistente: int,
    entrada: MensajeEntrada,
    db: SesionBD,
    usuario: UsuarioActual,
):
    """La IA responde con el contexto de las notas, tareas, eventos y documentos del asistente.
    Cada usuario tiene una cuota diaria y mensual de tokens.
    """
    asistente = asistente_del_usuario(db, id_asistente, usuario)
    return {"respuesta": generar_respuesta(db, asistente, entrada, usuario.id_usuario)}
