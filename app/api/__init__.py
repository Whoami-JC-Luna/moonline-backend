from fastapi import APIRouter

from app.api.routes import asistentes, auth, chat, documentos, eventos, notas, tareas, usuarios

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(usuarios.router)
api_router.include_router(asistentes.router)
api_router.include_router(tareas.router)
api_router.include_router(notas.router)
api_router.include_router(eventos.router)
api_router.include_router(documentos.router)
api_router.include_router(chat.router)
