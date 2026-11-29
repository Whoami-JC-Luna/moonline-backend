from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class DocumentoOut(BaseModel):
    """No expone la ruta en disco, solo la URL de descarga."""

    model_config = ConfigDict(from_attributes=True)

    id_documento: int
    titulo: str | None
    id_asistente: int | None
    tamano: int | None
    fecha_subida: datetime | None

    @computed_field  # type: ignore[prop-decorator]  # patrón documentado por Pydantic
    @property
    def url_archivo(self) -> str:
        return f"/documentos/{self.id_documento}/archivo"
