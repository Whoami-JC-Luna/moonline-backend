"""Genera migraciones/esquema.sql: el esquema MySQL completo, a partir de los modelos.

    python scripts/generar_esquema.py

Solo estructura (tablas, índices y claves ajenas), sin datos. Sirve para crear una
base de datos nueva; las migraciones numeradas actualizan una base ya existente.

tests/test_esquema.py falla si este fichero no coincide con los modelos.
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "migraciones" / "esquema.sql"

CABECERA = """\
-- Esquema completo de la base de datos de MoonLine (MySQL 8).
-- Generado desde app/models con scripts/generar_esquema.py: no editar a mano.
--
-- Para una base de datos nueva:  mysql -u USUARIO -p NOMBRE_BD < migraciones/esquema.sql
-- Para actualizar una existente, aplicar en orden las migraciones numeradas.
"""


def esquema() -> str:
    from sqlalchemy.dialects import mysql
    from sqlalchemy.schema import CreateIndex, CreateTable

    import app.models  # noqa: F401  (registra todas las tablas)
    from app.models.base import Base

    dialecto = mysql.dialect()
    bloques = [CABECERA]
    for tabla in Base.metadata.sorted_tables:
        sentencias = [str(CreateTable(tabla).compile(dialect=dialecto)).strip()]
        sentencias += [
            str(CreateIndex(i).compile(dialect=dialecto)).strip() for i in sorted(tabla.indexes, key=lambda i: i.name)
        ]
        bloques.append("\n".join(s + ";" for s in sentencias))
    texto = "\n\n".join(bloques).replace("\t", "    ")
    return "\n".join(linea.rstrip() for linea in texto.splitlines()) + "\n"


if __name__ == "__main__":
    os.environ.setdefault("DATABASE_URL", "sqlite://")
    os.environ.setdefault("JWT_SECRET", "x" * 32)
    os.environ.setdefault("OPENAI_API_KEY", "sin-uso")
    sys.path.insert(0, str(RAIZ))
    DESTINO.write_text(esquema(), encoding="utf-8")
    print(DESTINO.relative_to(RAIZ))
