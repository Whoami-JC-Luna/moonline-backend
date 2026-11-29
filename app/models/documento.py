import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ahora_utc
from app.models.documento_etiqueta import t_Documento_Etiqueta


class Documento(Base):
    __tablename__ = "Documento"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="Documento_ibfk_1"),
        Index("id_asistente", "id_asistente"),
    )

    id_documento: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str | None] = mapped_column(String(200))
    ruta: Mapped[str | None] = mapped_column(Text)
    id_asistente: Mapped[int | None] = mapped_column(Integer)

    fecha_subida: Mapped[datetime.datetime] = mapped_column(DateTime, default=ahora_utc)
    tamano: Mapped[int | None] = mapped_column(Integer)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="documentos")
    etiquetas: Mapped[list["Etiqueta"]] = relationship(secondary=t_Documento_Etiqueta, back_populates="documentos")


if TYPE_CHECKING:
    from .asistente import Asistente
    from .etiqueta import Etiqueta
