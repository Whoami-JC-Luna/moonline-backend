import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decodificar_token_jwt
from app.db.session import get_db
from app.models import Usuario
from app.services import sesiones

logger = logging.getLogger("moonline.seguridad")

# Ruta a la que el botón Authorize de Swagger envía el formulario OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

_NO_AUTENTICADO = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="No autenticado o sesión caducada",
    headers={"WWW-Authenticate": "Bearer"},
)

SesionBD = Annotated[Session, Depends(get_db)]


def get_current_user(request: Request, token: Annotated[str, Depends(oauth2_scheme)], db: SesionBD) -> Usuario:
    """Usuario del token Bearer. Además de la firma, exige que su sesión (`sid`) siga activa."""
    payload = decodificar_token_jwt(token)
    if payload is None:
        logger.info("Token rechazado ip=%s ruta=%s", request.client.host if request.client else "-", request.url.path)
        raise _NO_AUTENTICADO

    try:
        id_usuario = int(payload["sub"])
        id_sesion = str(payload["sid"])
    except (KeyError, ValueError):
        raise _NO_AUTENTICADO from None

    user = db.get(Usuario, id_usuario)
    if not user or not sesiones.sesion_activa(db, id_sesion, id_usuario):
        raise _NO_AUTENTICADO

    request.state.id_sesion = id_sesion
    return user


UsuarioActual = Annotated[Usuario, Depends(get_current_user)]
