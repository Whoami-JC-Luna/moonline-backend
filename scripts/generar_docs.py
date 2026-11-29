"""Genera la documentación estática de la API en docs/.

    python scripts/generar_docs.py

- docs/openapi.json: especificación OpenAPI.
- docs/index.html: la misma documentación con Redoc. Se abre sin servidor y sirve
  tal cual en GitHub Pages.

tests/test_openapi.py falla si estos ficheros no coinciden con la API.
"""

import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"

REDOC_URL = "https://cdn.jsdelivr.net/npm/redoc@2.5.4/bundles/redoc.standalone.js"
REDOC_SRI = "sha384-w447zOpYfw/1Tv/5AK9NfHTlQIqE3RVR6KY62jCyy9zNDgO64cMwGGP1Fj0zJVf5"

PLANTILLA = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titulo} · Documentación</title>
  <style>body {{ margin: 0; }}</style>
</head>
<body>
  <div id="redoc"></div>
  <script src="{redoc_url}" integrity="{redoc_sri}" crossorigin="anonymous"></script>
  <script>
    const spec = {spec};
    Redoc.init(spec, {{
      expandResponses: "200,201",
      requiredPropsFirst: true,
      hideHostname: true,
      theme: {{ colors: {{ primary: {{ main: "#4338ca" }} }} }}
    }}, document.getElementById("redoc"));
  </script>
</body>
</html>
"""


def documentos(app) -> dict[str, str]:
    """Contenido de cada fichero de docs/, generado a partir de la app."""
    spec = app.openapi()
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2) + "\n"
    html = PLANTILLA.format(
        titulo=spec["info"]["title"],
        redoc_url=REDOC_URL,
        redoc_sri=REDOC_SRI,
        spec=json.dumps(spec, ensure_ascii=False).replace("</", "<\\/"),  # no cerrar el <script>
    )
    return {"openapi.json": spec_json, "index.html": html}


if __name__ == "__main__":
    # Generar la documentación no conecta con la BD ni con OpenAI: bastan valores de relleno
    os.environ.setdefault("DATABASE_URL", "sqlite://")
    os.environ.setdefault("JWT_SECRET", "x" * 32)
    os.environ.setdefault("OPENAI_API_KEY", "sin-uso")
    sys.path.insert(0, str(RAIZ))

    from app.main import app

    DOCS.mkdir(exist_ok=True)
    for nombre, contenido in documentos(app).items():
        (DOCS / nombre).write_text(contenido, encoding="utf-8")
        print(f"docs/{nombre}")
