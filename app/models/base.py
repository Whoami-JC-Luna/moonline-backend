from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def ahora_utc() -> datetime:
    """UTC sin zona horaria (DATETIME de MySQL no la guarda). Usar `default=ahora_utc`, sin paréntesis."""
    return datetime.now(UTC).replace(tzinfo=None)
