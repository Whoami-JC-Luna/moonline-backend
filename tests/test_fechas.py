import time
from datetime import UTC, datetime, timedelta


def _nota(client, ana, contenido: str) -> dict:
    r = client.post("/notas", json={"contenido": contenido}, headers=ana["headers"])
    assert r.status_code == 200, r.text
    return r.json()


def test_cada_nota_tiene_su_propia_fecha_de_creacion(client, ana):
    primera = _nota(client, ana, "primera")
    time.sleep(0.05)
    segunda = _nota(client, ana, "segunda")
    assert segunda["fecha_creacion"] > primera["fecha_creacion"]


def test_la_fecha_es_la_actual_en_utc(client, ana):
    creada = datetime.fromisoformat(_nota(client, ana, "ahora")["fecha_creacion"])
    ahora = datetime.now(UTC).replace(tzinfo=None)
    assert abs(ahora - creada) < timedelta(seconds=5)


def test_editar_una_nota_actualiza_su_fecha(client, ana):
    nota = _nota(client, ana, "original")

    def editar(contenido: str) -> dict:
        time.sleep(0.05)
        r = client.patch(f"/notas/{nota['id_nota']}", json={"contenido": contenido}, headers=ana["headers"])
        return r.json()

    primera, segunda = editar("v2"), editar("v3")
    assert segunda["fecha_creacion"] == nota["fecha_creacion"]
    assert segunda["fecha_actualizacion"] > primera["fecha_actualizacion"] > nota["fecha_actualizacion"]


def test_hora_de_evento_mantiene_el_formato(client, ana):
    evento = {"titulo": "Revisión", "fecha": "2026-12-10T00:00:00"}
    r = client.post("/eventos", json={**evento, "hora": "10:30"}, headers=ana["headers"])
    assert r.status_code == 200, r.text
    assert r.json()["hora"] == "10:30:00"

    assert client.post("/eventos", json={**evento, "hora": ""}, headers=ana["headers"]).json()["hora"] is None
    assert client.post("/eventos", json={**evento, "hora": "25:00"}, headers=ana["headers"]).status_code == 422
