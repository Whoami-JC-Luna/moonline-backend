from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.documento_etiqueta import t_Documento_Etiqueta
from app.models.nota_etiqueta import t_Nota_Etiqueta


class Etiqueta(Base):
    __tablename__ = "Etiqueta"

    id_etiqueta: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str | None] = mapped_column(String(100))

    notas: Mapped[list["Nota"]] = relationship(secondary=t_Nota_Etiqueta, back_populates="etiquetas")
    documentos: Mapped[list["Documento"]] = relationship(secondary=t_Documento_Etiqueta, back_populates="etiquetas")


if TYPE_CHECKING:
    from .documento import Documento  # noqa: F401
    from .nota import Nota  # noqa: F401
