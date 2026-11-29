from typing import TYPE_CHECKING

from sqlalchemy import ForeignKeyConstraint, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Integracion(Base):
    __tablename__ = "Integracion"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="Integracion_ibfk_1"),
        Index("id_asistente", "id_asistente"),
    )

    id_integracion: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str | None] = mapped_column(String(100))
    token: Mapped[str | None] = mapped_column(Text)
    id_asistente: Mapped[int | None] = mapped_column(Integer)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="integraciones")


if TYPE_CHECKING:
    from .asistente import Asistente
