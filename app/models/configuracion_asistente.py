from typing import TYPE_CHECKING

from sqlalchemy import ForeignKeyConstraint, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ConfiguracionAsistente(Base):
    __tablename__ = "ConfiguracionAsistente"
    __table_args__ = (
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="ConfiguracionAsistente_ibfk_1"),
        Index("id_asistente", "id_asistente", unique=True),
    )

    id_config: Mapped[int] = mapped_column(Integer, primary_key=True)
    prompt_personalidad: Mapped[str | None] = mapped_column(Text)
    id_asistente: Mapped[int | None] = mapped_column(Integer)

    asistente: Mapped["Asistente | None"] = relationship(back_populates="configuracion")


if TYPE_CHECKING:
    from .asistente import Asistente
