import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Evento(Base):
    __tablename__ = "Evento"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="Evento_ibfk_1"),
        ForeignKeyConstraint(["id_usuario"], ["Usuario.id_usuario"], name="fk_evento_usuario"),
        Index("id_asistente", "id_asistente"),
        Index("id_usuario", "id_usuario"),
    )

    id_evento: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str | None] = mapped_column(String(200))
    descripcion: Mapped[str | None] = mapped_column(Text)
    hora: Mapped[datetime.time | None] = mapped_column(Time)
    fecha: Mapped[datetime.datetime | None] = mapped_column(DateTime)
    id_asistente: Mapped[int | None] = mapped_column(Integer)
    id_usuario: Mapped[int] = mapped_column(Integer, nullable=False)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="eventos")


if TYPE_CHECKING:
    from .asistente import Asistente
