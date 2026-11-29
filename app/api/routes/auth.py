import logging
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.core import fuerza_bruta
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import hash_password, necesita_rehash, verificar_password, verificar_password_simulada
from app.models import Usuario
from app.models.base import ahora_utc
from app.schemas import Mensaje, MensajeSesiones, TokenAcceso, UsuarioLogin, UsuarioResumen
from app.services import sesiones
from app.services.captcha import captcha_disponible, verificar_captcha

router = APIRouter(tags=["Autenticación"], responses=errores(422))
logger = logging.getLogger("moonline.seguridad")

_CREDENCIALES_INCORRECTAS = "Email o contraseña incorrectos"
_RUTA_COOKIE = "/auth/refresh"  # el navegador solo envía la cookie a esta ruta


def _ip(request: Request) -> str:
    return request.client.host if request.client else "-"


def _poner_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=settings.REFRESH_EXPIRE_DIAS * 24 * 3600,
        path=_RUTA_COOKIE,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )


def _borrar_cookie(response: Response) -> None:
    response.delete_cookie(
        settings.REFRESH_COOKIE_NAME,
        path=_RUTA_COOKIE,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )


def _respuesta_tokens(response: Response, tokens: sesiones.Tokens) -> TokenAcceso:
    _poner_cookie(response, tokens.refresh_token)
    u = tokens.usuario
    return TokenAcceso(
        access_token=tokens.access_token,
        expires_in=settings.JWT_EXPIRE_MINUTES * 60,
        usuario=UsuarioResumen(id_usuario=u.id_usuario, nombre_usuario=u.nombre_usuario, email=u.email, rol=u.rol),
    )


def _comprobar_origen(request: Request) -> None:
    """Comprobación de Origin además de SameSite. Sin Origin, la petición no viene de un navegador."""
    origen = request.headers.get("origin")
    if origen is not None and origen not in settings.CORS_ORIGINS:
        logger.warning("Origen no permitido en %s ip=%s origen=%s", request.url.path, _ip(request), origen[:100])
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Origen no permitido")


def _autenticar(request: Request, db: Session, email: str, password: str, captcha_token: str | None) -> Usuario:
    email = email.strip().lower()
    ip = _ip(request)

    espera = fuerza_bruta.segundos_de_espera(email, ip)
    if espera:
        logger.warning("Login frenado por intentos fallidos ip=%s espera=%ss", ip, espera)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Demasiados intentos fallidos. Espera {espera} segundos y vuelve a intentarlo.",
            headers={"Retry-After": str(espera)},
        )

    if fuerza_bruta.requiere_captcha(email):
        if captcha_disponible():
            if not verificar_captcha(captcha_token, ip):
                # con este 403 el frontend muestra el CAPTCHA y reintenta
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Completa la verificación de seguridad (CAPTCHA) para iniciar sesión.",
                )
        else:
            logger.warning("Muchos fallos contra una cuenta desde varias IP y CAPTCHA sin configurar ip=%s", ip)

    user = db.scalars(select(Usuario).where(Usuario.email == email)).first()
    if user is None:
        verificar_password_simulada(password)
    if user is None or not verificar_password(password, user.password):
        fuerza_bruta.registrar_fallo(email, ip)
        logger.warning("Login fallido ip=%s", ip)
        # 400 y no 401: el frontend trata el 401 como "sesión caducada"
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=_CREDENCIALES_INCORRECTAS)

    fuerza_bruta.registrar_exito(email, ip)
    user.ultimo_login = ahora_utc()
    if necesita_rehash(user.password):  # hash bcrypt de antes de Argon2id: se migra al entrar
        user.password = hash_password(password)
        logger.info("Hash de contraseña migrado a Argon2id usuario=%s", user.id_usuario)
    logger.info("Login correcto usuario=%s ip=%s", user.id_usuario, ip)
    return user


@router.post("/login", response_model=TokenAcceso, summary="Iniciar sesión", responses=errores(400, 403, 429, 503))
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(request: Request, response: Response, usuario: UsuarioLogin, db: SesionBD):
    """Login con JSON. Devuelve el token de acceso y deja el refresh token en una cookie HttpOnly.

    Si la cuenta recibe un ataque distribuido responde 403 y hay que repetir la petición con `captcha_token`."""
    user = _autenticar(request, db, usuario.email, usuario.password, usuario.captcha_token)
    return _respuesta_tokens(response, sesiones.crear_sesion(db, user))


@router.post(
    "/token", response_model=TokenAcceso, summary="Iniciar sesión (formulario OAuth2)", responses=errores(400, 429)
)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login_formulario(
    request: Request,
    response: Response,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: SesionBD,
):
    """Mismo login en formato OAuth2 (el email va en *username*)."""
    user = _autenticar(request, db, form.username, form.password, captcha_token=None)
    return _respuesta_tokens(response, sesiones.crear_sesion(db, user))


@router.post(
    "/auth/refresh", response_model=TokenAcceso, summary="Renovar el token de acceso", responses=errores(401, 403, 429)
)
@limiter.limit(settings.RATE_LIMIT_REFRESH)
def refrescar(
    request: Request,
    response: Response,
    db: SesionBD,
    refresh_token: Annotated[str | None, Cookie(alias=settings.REFRESH_COOKIE_NAME)] = None,
):
    """Canjea la cookie de refresh por tokens nuevos. Reutilizar un refresh token revoca la sesión."""
    _comprobar_origen(request)
    try:
        if not refresh_token:
            raise sesiones.RefreshInvalido
        tokens = sesiones.rotar(db, refresh_token)
    except sesiones.RefreshInvalido:
        logger.info("Refresh rechazado ip=%s", _ip(request))
        error = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Sesión caducada. Vuelve a iniciar sesión."},
        )
        _borrar_cookie(error)
        return error
    return _respuesta_tokens(response, tokens)


@router.post("/auth/logout", response_model=Mensaje, summary="Cerrar sesión", responses=errores(401))
def logout(request: Request, response: Response, db: SesionBD, usuario: UsuarioActual):
    """Cierra la sesión actual."""
    sesiones.revocar_sesion(db, request.state.id_sesion)
    _borrar_cookie(response)
    logger.info("Logout usuario=%s", usuario.id_usuario)
    return {"mensaje": "Sesión cerrada"}


@router.post(
    "/auth/logout-todas", response_model=MensajeSesiones, summary="Cerrar todas las sesiones", responses=errores(401)
)
def logout_todas(response: Response, db: SesionBD, usuario: UsuarioActual):
    """Cierra todas las sesiones del usuario."""
    revocadas = sesiones.revocar_todas(db, usuario.id_usuario)
    _borrar_cookie(response)
    logger.info("Logout de todas las sesiones usuario=%s sesiones=%s", usuario.id_usuario, revocadas)
    return {"mensaje": "Se han cerrado todas las sesiones", "sesiones_cerradas": revocadas}
