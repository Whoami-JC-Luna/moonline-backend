"""Sesiones y refresh tokens.

El id de la sesión viaja en el JWT (`sid`): revocarla invalida sus tokens de acceso.
Cada refresh token es de un solo uso y solo se guarda su SHA-256 (es aleatorio de
256 bits, así que no necesita un hash lento como bcrypt).
"""

import datetime

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Sesion(Base):
    __tablename__ = "Sesion"
    __table_args__ = (
        ForeignKeyConstraint(["id_usuario"], ["Usuario.id_usuario"], name="fk_sesion_usuario"),
        Index("id_usuario", "id_usuario"),
    )

    id_sesion: Mapped[str] = mapped_column(String(32), primary_key=True)  # UUID4 en hexadecimal
    id_usuario: Mapped[int] = mapped_column(Integer, nullable=False)
    creada: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    expira_max: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    ultimo_uso: Mapped[datetime.datetime | None] = mapped_column(DateTime)
    revocada_en: Mapped[datetime.datetime | None] = mapped_column(DateTime)

    # necesaria para que SQLAlchemy inserte la sesión antes que sus tokens
    tokens: Mapped[list["RefreshToken"]] = relationship(back_populates="sesion", passive_deletes=True)


class RefreshToken(Base):
    __tablename__ = "RefreshToken"
    __table_args__ = (
        ForeignKeyConstraint(["id_sesion"], ["Sesion.id_sesion"], name="fk_refresh_sesion", ondelete="CASCADE"),
        Index("token_hash", "token_hash", unique=True),
        Index("id_sesion", "id_sesion"),
    )

    id_refresh: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_sesion: Mapped[str] = mapped_column(String(32), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    creado: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    expira: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    usado_en: Mapped[datetime.datetime | None] = mapped_column(DateTime)

    sesion: Mapped[Sesion] = relationship(back_populates="tokens")
