from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ahora_utc


class Nota(Base):
    __tablename__ = "Nota"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="Nota_ibfk_1"),
        ForeignKeyConstraint(["id_usuario"], ["Usuario.id_usuario"], name="fk_nota_usuario"),
        Index("id_asistente", "id_asistente"),
        Index("id_usuario", "id_usuario"),
    )

    id_nota: Mapped[int] = mapped_column(Integer, primary_key=True)
    contenido: Mapped[str | None] = mapped_column(Text)
    id_asistente: Mapped[int | None] = mapped_column(Integer)
    id_usuario: Mapped[int] = mapped_column(Integer)

    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=ahora_utc)
    fecha_actualizacion: Mapped[datetime] = mapped_column(DateTime, default=ahora_utc, onupdate=ahora_utc)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="notas")
    etiquetas: Mapped[list["Etiqueta"]] = relationship(secondary="Nota_Etiqueta", back_populates="notas")


if TYPE_CHECKING:
    from .asistente import Asistente
    from .etiqueta import Etiqueta
