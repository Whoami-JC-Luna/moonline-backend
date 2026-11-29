import logging

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.core.config import settings
from app.core.politica_password import comprobar_politica
from app.core.rate_limit import limiter
from app.core.security import hash_password, verificar_password
from app.models import Usuario
from app.schemas import CambioPassword, MensajeSesiones, UsuarioCreate, UsuarioPerfil, UsuarioRegistrado
from app.services import sesiones

router = APIRouter(prefix="/usuarios", tags=["Usuarios"], responses=errores(422))
logger = logging.getLogger("moonline.seguridad")

# No indica si el repetido es el email o el nombre de usuario
_YA_REGISTRADO = "No se ha podido completar el registro: el email o el nombre de usuario ya están en uso."


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=UsuarioRegistrado,
    summary="Registrarse",
    responses=errores(409, 429),
)
@limiter.limit(settings.RATE_LIMIT_REGISTRO)
def registrar_usuario(request: Request, usuario: UsuarioCreate, db: SesionBD):
    """La contraseña debe tener al menos 15 caracteres, no ser común ni aparecer en filtraciones
    conocidas y no contener el nombre de usuario ni el email.
    """
    email = usuario.email.lower()

    incumplimientos = comprobar_politica(
        usuario.password,
        contexto=[usuario.nombre_usuario, email, email.split("@")[0], usuario.nombre, usuario.apellido],
    )
    if incumplimientos:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=" ".join(incumplimientos))

    existe = db.scalars(
        select(Usuario.id_usuario).where(or_(Usuario.email == email, Usuario.nombre_usuario == usuario.nombre_usuario))
    ).first()
    if existe:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_YA_REGISTRADO)

    nuevo = Usuario(
        nombre_usuario=usuario.nombre_usuario,
        nombre=usuario.nombre,
        apellido=usuario.apellido,
        email=email,
        password=hash_password(usuario.password),
        fecha_nacimiento=usuario.fecha_nacimiento,
        avatar_url=usuario.avatar_url,
        biografia=usuario.biografia,
    )
    db.add(nuevo)
    try:
        db.commit()
    except IntegrityError:  # registro simultáneo con los mismos datos
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_YA_REGISTRADO) from None
    db.refresh(nuevo)
    logger.info("Usuario registrado usuario=%s", nuevo.id_usuario)

    return {
        "id": nuevo.id_usuario,
        "nombre_usuario": nuevo.nombre_usuario,
        "email": nuevo.email,
        "mensaje": "Usuario registrado correctamente",
    }


@router.put(
    "/me/password", response_model=MensajeSesiones, summary="Cambiar la contraseña", responses=errores(400, 401, 429)
)
@limiter.limit(settings.RATE_LIMIT_CAMBIO_PASSWORD)
def cambiar_password(
    request: Request,
    cambio: CambioPassword,
    db: SesionBD,
    usuario: UsuarioActual,
):
    """Cambia la contraseña (exige la actual) y cierra el resto de sesiones."""
    if not verificar_password(cambio.password_actual, usuario.password):
        logger.warning("Cambio de contraseña con la actual incorrecta usuario=%s", usuario.id_usuario)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La contraseña actual no es correcta.")

    incumplimientos = comprobar_politica(
        cambio.password_nueva,
        contexto=[
            usuario.nombre_usuario,
            usuario.email,
            (usuario.email or "").split("@")[0],
            usuario.nombre,
            usuario.apellido,
        ],
    )
    if cambio.password_nueva == cambio.password_actual:
        incumplimientos.append("La contraseña nueva debe ser distinta de la actual.")
    if incumplimientos:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=" ".join(incumplimientos))

    usuario.password = hash_password(cambio.password_nueva)
    # revocar_todas hace el commit: contraseña y revocación van en la misma transacción
    cerradas = sesiones.revocar_todas(db, usuario.id_usuario, excepto=request.state.id_sesion)
    logger.info("Contraseña cambiada usuario=%s otras_sesiones_cerradas=%s", usuario.id_usuario, cerradas)
    return {"mensaje": "Contraseña cambiada. Se han cerrado tus otras sesiones.", "sesiones_cerradas": cerradas}


@router.get("/me", response_model=UsuarioPerfil, summary="Ver mi perfil", responses=errores(401))
def mi_perfil(usuario: UsuarioActual):
    """Perfil del usuario autenticado."""
    return usuario
