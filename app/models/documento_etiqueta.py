from sqlalchemy import Column, ForeignKeyConstraint, Index, Integer, Table

from app.models.base import Base

t_Documento_Etiqueta = Table(
    "Documento_Etiqueta",
    Base.metadata,
    Column("id_documento", Integer, primary_key=True, nullable=False),
    Column("id_etiqueta", Integer, primary_key=True, nullable=False),
    ForeignKeyConstraint(["id_documento"], ["Documento.id_documento"], name="Documento_Etiqueta_ibfk_1"),
    ForeignKeyConstraint(["id_etiqueta"], ["Etiqueta.id_etiqueta"], name="Documento_Etiqueta_ibfk_2"),
    Index("id_etiqueta", "id_etiqueta"),
)
