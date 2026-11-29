from typing import TYPE_CHECKING

from sqlalchemy import ForeignKeyConstraint, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Asistente(Base):
    __tablename__ = "Asistente"
    __table_args__ = (
        ForeignKeyConstraint(["id_usuario"], ["Usuario.id_usuario"], name="Asistente_ibfk_1"),
        Index("id_usuario", "id_usuario"),
    )

    id_asistente: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str | None] = mapped_column(String(100))
    id_usuario: Mapped[int | None] = mapped_column(Integer)

    usuario: Mapped["Usuario | None"] = relationship(back_populates="asistentes")
    configuracion: Mapped["ConfiguracionAsistente | None"] = relationship(back_populates="asistente")  # 1 a 1
    documentos: Mapped[list["Documento"]] = relationship(back_populates="asistente")
    eventos: Mapped[list["Evento"]] = relationship(back_populates="asistente")
    historial: Mapped[list["Historial"]] = relationship(back_populates="asistente")
    integraciones: Mapped[list["Integracion"]] = relationship(back_populates="asistente")
    mensajes: Mapped[list["MensajeChat"]] = relationship(back_populates="asistente")
    notas: Mapped[list["Nota"]] = relationship(back_populates="asistente")
    tareas: Mapped[list["Tarea"]] = relationship(back_populates="asistente")


if TYPE_CHECKING:
    from .configuracion_asistente import ConfiguracionAsistente  # noqa: F401
    from .documento import Documento  # noqa: F401
    from .evento import Evento  # noqa: F401
    from .historial import Historial  # noqa: F401
    from .integracion import Integracion  # noqa: F401
    from .mensaje_chat import MensajeChat  # noqa: F401
    from .nota import Nota  # noqa: F401
    from .tarea import Tarea  # noqa: F401
    from .usuario import Usuario  # noqa: F401
