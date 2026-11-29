from pathlib import Path

import pytest

from app import schemas
from app.main import app
from scripts.generar_docs import documentos
from tests.conftest import PASSWORD


def test_openapi_served(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    data = r.json()
    assert "openapi" in data
    assert "paths" in data


def test_authorize_de_swagger_funciona(client, ana):
    esquemas = client.get("/openapi.json").json()["components"]["securitySchemes"]
    token_url = next(iter(esquemas.values()))["flows"]["password"]["tokenUrl"]

    r = client.post(f"/{token_url}", data={"username": "ana@ejemplo.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    cabeceras = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/usuarios/me", headers=cabeceras).status_code == 200


def test_todas_las_rutas_declaran_su_respuesta(client):
    """Sin response_model, FastAPI documenta la respuesta con un esquema vacío `{}`."""
    sin_esquema = []
    for ruta, metodos in client.get("/openapi.json").json()["paths"].items():
        for metodo, op in metodos.items():
            respuesta_ok = next(v for k, v in op["responses"].items() if k.startswith("2"))
            esquema = respuesta_ok.get("content", {}).get("application/json", {}).get("schema")
            if esquema is not None and not esquema:
                sin_esquema.append(f"{metodo.upper()} {ruta}")
    assert sin_esquema == []


def test_documentacion_estatica_al_dia():
    for nombre, contenido in documentos(app).items():
        en_disco = (Path(__file__).resolve().parents[1] / "docs" / nombre).read_text(encoding="utf-8")
        assert en_disco == contenido, f"docs/{nombre} desactualizado: ejecuta python scripts/generar_docs.py"


def test_rutas_protegidas_documentan_el_401(client):
    for ruta, metodos in client.get("/openapi.json").json()["paths"].items():
        for metodo, op in metodos.items():
            if op.get("security"):
                assert "401" in op["responses"], f"{metodo.upper()} {ruta}"


@pytest.mark.parametrize(
    "esquema", [m for m in vars(schemas).values() if isinstance(m, type) and "json_schema_extra" in m.model_config]
)
def test_los_ejemplos_de_la_documentacion_son_validos(esquema):
    for ejemplo in esquema.model_config["json_schema_extra"]["examples"]:
        esquema.model_validate(ejemplo)


def test_perfil_no_expone_campos_internos(client, ana):
    perfil = client.get("/usuarios/me", headers=ana["headers"]).json()
    assert {"password", "codigo_verificacion", "verificado", "ultimo_login"}.isdisjoint(perfil)
    assert perfil["email"] == "ana@ejemplo.com"


def test_root_status(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["estado"] == "ok"
