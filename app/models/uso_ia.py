import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ahora_utc


class UsoIA(Base):
    __tablename__ = "UsoIA"
    __table_args__ = (
        ForeignKeyConstraint(["id_usuario"], ["Usuario.id_usuario"], name="UsoIA_ibfk_1"),
        ForeignKeyConstraint(["id_asistente"], ["Asistente.id_asistente"], name="UsoIA_ibfk_2"),
        Index("id_usuario", "id_usuario"),
        Index("id_asistente", "id_asistente"),
    )

    id_uso: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_usuario: Mapped[int] = mapped_column(Integer, nullable=False)
    id_asistente: Mapped[int | None] = mapped_column(Integer)

    fecha: Mapped[datetime.datetime] = mapped_column(DateTime, default=ahora_utc)
    tokens_prompt: Mapped[int] = mapped_column(Integer, default=0)
    tokens_completion: Mapped[int] = mapped_column(Integer, default=0)
    tokens_total: Mapped[int] = mapped_column(Integer, default=0)

    usuario: Mapped["Usuario | None"] = relationship()
    asistente: Mapped["Asistente | None"] = relationship()


if TYPE_CHECKING:
    from .asistente import Asistente
    from .usuario import Usuario
