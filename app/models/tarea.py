import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ahora_utc


class Tarea(Base):
    __tablename__ = "Tarea"

    id_tarea: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("Usuario.id_usuario"), nullable=False)
    id_asistente: Mapped[int | None] = mapped_column(Integer, ForeignKey("Asistente.id_asistente"))

    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str | None] = mapped_column(String(20), default="pendiente")  # pendiente, en_progreso, completada
    prioridad: Mapped[str | None] = mapped_column(String(10), default="media")  # baja, media, alta
    fecha_limite: Mapped[datetime.date | None] = mapped_column(Date)
    fecha_creacion: Mapped[datetime.datetime | None] = mapped_column(DateTime, default=ahora_utc)
    fecha_actualizacion: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, default=ahora_utc, onupdate=ahora_utc
    )

    usuario: Mapped["Usuario"] = relationship(back_populates="tareas")
    asistente: Mapped["Asistente | None"] = relationship(back_populates="tareas")


if TYPE_CHECKING:
    from .asistente import Asistente
    from .usuario import Usuario
