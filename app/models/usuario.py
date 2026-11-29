import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Index, Integer, String, Text, text
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Usuario(Base):
    __tablename__ = "Usuario"
    __table_args__ = (Index("email", "email", unique=True), Index("nombre_usuario", "nombre_usuario", unique=True))

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre_usuario: Mapped[str | None] = mapped_column(String(100))
    nombre: Mapped[str | None] = mapped_column(String(50))
    apellido: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(100))
    password: Mapped[str | None] = mapped_column(String(255))
    fecha_nacimiento: Mapped[datetime.date | None] = mapped_column(Date)
    fecha_registro: Mapped[datetime.datetime | None] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    # TINYINT(1) en MySQL; Integer en otros motores (SQLite de los tests)
    verificado: Mapped[int | None] = mapped_column(
        Integer().with_variant(TINYINT(1), "mysql"), server_default=text("'0'")
    )
    codigo_verificacion: Mapped[str | None] = mapped_column(String(100))
    ultimo_login: Mapped[datetime.datetime | None] = mapped_column(DateTime)
    rol: Mapped[str | None] = mapped_column(String(20), server_default=text("'USER'"))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    biografia: Mapped[str | None] = mapped_column(Text)

    asistentes: Mapped[list["Asistente"]] = relationship(back_populates="usuario")
    tareas: Mapped[list["Tarea"]] = relationship(back_populates="usuario")


if TYPE_CHECKING:
    from .asistente import Asistente  # noqa: F401
    from .tarea import Tarea  # noqa: F401
