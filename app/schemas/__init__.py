"""Esquemas Pydantic: validan lo que entra y definen lo que sale de la API."""

from .asistente import (  # noqa: F401
    AsistenteConConfig,
    AsistenteCreate,
    AsistenteOut,
    ConfigResumen,
    ConfiguracionAsistenteCreate,
    ConfiguracionAsistenteOut,
)
from .chat import MensajeEntrada, RespuestaChat  # noqa: F401
from .comun import Mensaje, MensajeSesiones  # noqa: F401
from .documento import DocumentoOut  # noqa: F401
from .evento import EventoCreate, EventoOut  # noqa: F401
from .nota import NotaCreate, NotaOut, NotaUpdate  # noqa: F401
from .tarea import TareaCreate, TareaOut, TareaUpdate  # noqa: F401
from .usuario import (  # noqa: F401
    CambioPassword,
    TokenAcceso,
    UsuarioCreate,
    UsuarioLogin,
    UsuarioPerfil,
    UsuarioRegistrado,
    UsuarioResumen,
)
