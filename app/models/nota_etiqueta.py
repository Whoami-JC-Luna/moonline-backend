from sqlalchemy import Column, ForeignKeyConstraint, Index, Integer, Table

from app.models.base import Base

t_Nota_Etiqueta = Table(
    "Nota_Etiqueta",
    Base.metadata,
    Column("id_nota", Integer, primary_key=True, nullable=False),
    Column("id_etiqueta", Integer, primary_key=True, nullable=False),
    ForeignKeyConstraint(["id_etiqueta"], ["Etiqueta.id_etiqueta"], name="Nota_Etiqueta_ibfk_2"),
    ForeignKeyConstraint(["id_nota"], ["Nota.id_nota"], name="Nota_Etiqueta_ibfk_1"),
    Index("id_etiqueta", "id_etiqueta"),
)
