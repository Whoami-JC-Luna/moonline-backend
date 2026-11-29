import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Historial(Base):
    __tablename__ = "Historial"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="Historial_ibfk_1"),
        Index("id_asistente", "id_asistente"),
    )

    id_historial: Mapped[int] = mapped_column(Integer, primary_key=True)
    contenido: Mapped[str | None] = mapped_column(Text)
    fecha: Mapped[datetime.datetime | None] = mapped_column(DateTime)
    id_asistente: Mapped[int | None] = mapped_column(Integer)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="historial")


if TYPE_CHECKING:
    from .asistente import Asistente
