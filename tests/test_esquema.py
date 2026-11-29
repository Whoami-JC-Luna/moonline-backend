import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_esquema_sql_al_dia():
    # En un proceso aparte: conftest.py renombra los índices para SQLite
    generado = subprocess.run(
        [sys.executable, "-c", "from scripts.generar_esquema import esquema; print(esquema(), end='')"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    en_disco = (RAIZ / "migraciones" / "esquema.sql").read_text(encoding="utf-8")
    assert en_disco == generado, "migraciones/esquema.sql desactualizado: ejecuta python scripts/generar_esquema.py"


def test_esquema_sin_datos():
    sql = (RAIZ / "migraciones" / "esquema.sql").read_text(encoding="utf-8")
    assert not re.search(r"(?im)^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", sql)
