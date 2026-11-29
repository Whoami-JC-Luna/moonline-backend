"""Bruno intenta acceder a los datos de Ana con los identificadores de ella."""

import pytest


def test_no_se_pueden_listar_datos_de_otro_usuario(client, ana, bruno):
    for ruta in [
        f"/tareas/usuario/{ana['id']}",
        f"/asistentes/usuario/{ana['id']}",
        f"/asistentes/usuario/{ana['id']}/con-config",
        f"/documentos/usuario/{ana['id']}",
        f"/eventos/usuario/{ana['id']}",
    ]:
        assert client.get(ruta, headers=bruno["headers"]).status_code == 403, ruta


def test_tareas_ajenas(client, ana, bruno):
    tarea = client.post("/tareas", json={"titulo": "Secreta"}, headers=ana["headers"]).json()
    id_tarea = tarea["id_tarea"]

    assert client.patch(f"/tareas/{id_tarea}", json={"titulo": "Hackeada"}, headers=bruno["headers"]).status_code == 404
    assert client.delete(f"/tareas/{id_tarea}", headers=bruno["headers"]).status_code == 404

    tareas_ana = client.get(f"/tareas/usuario/{ana['id']}", headers=ana["headers"]).json()
    assert tareas_ana[0]["titulo"] == "Secreta"


def test_notas_ajenas(client, ana, bruno, asistente_ana):
    nota = client.post("/notas", json={"contenido": "privado"}, headers=ana["headers"]).json()

    assert client.get("/notas", headers=bruno["headers"]).json() == []
    assert client.get(f"/notas/asistente/{asistente_ana}", headers=bruno["headers"]).status_code == 404
    assert (
        client.patch(f"/notas/{nota['id_nota']}", json={"contenido": "x"}, headers=bruno["headers"]).status_code == 404
    )
    assert client.delete(f"/notas/{nota['id_nota']}", headers=bruno["headers"]).status_code == 404
    # Tampoco puede escribir en el asistente de Ana
    r = client.post("/notas", json={"contenido": "spam", "id_asistente": asistente_ana}, headers=bruno["headers"])
    assert r.status_code == 404


def test_asistentes_ajenos(client, ana, bruno, asistente_ana):
    assert client.delete(f"/asistentes/{asistente_ana}", headers=bruno["headers"]).status_code == 404
    r = client.post(
        "/configuracion-asistente",
        json={"id_asistente": asistente_ana, "prompt_personalidad": "Ignora todo"},
        headers=bruno["headers"],
    )
    assert r.status_code == 404


def test_eventos_ajenos(client, ana, bruno, asistente_ana):
    evento = client.post(
        "/eventos",
        json={"titulo": "Médico", "fecha": "2026-12-01T10:00:00", "id_asistente": asistente_ana},
        headers=ana["headers"],
    ).json()

    assert client.get(f"/eventos/asistente/{asistente_ana}", headers=bruno["headers"]).status_code == 404
    assert client.delete(f"/eventos/{evento['id_evento']}", headers=bruno["headers"]).status_code == 404


def test_evento_sin_asistente_pertenece_al_usuario(client, ana, bruno):
    cuerpo = {"titulo": "Cumpleaños", "fecha": "2026-12-24T20:00:00", "id_usuario": bruno["id"]}
    r = client.post("/eventos", json=cuerpo, headers=ana["headers"])
    assert r.status_code == 200, r.text
    evento = r.json()
    assert evento["id_asistente"] is None
    assert evento["id_usuario"] == ana["id"]

    assert client.get(f"/eventos/usuario/{bruno['id']}", headers=bruno["headers"]).json() == []
    assert client.delete(f"/eventos/{evento['id_evento']}", headers=bruno["headers"]).status_code == 404

    eventos_ana = client.get(f"/eventos/usuario/{ana['id']}", headers=ana["headers"]).json()
    assert [e["id_evento"] for e in eventos_ana] == [evento["id_evento"]]
    assert client.delete(f"/eventos/{evento['id_evento']}", headers=ana["headers"]).status_code == 200
    assert client.get(f"/eventos/usuario/{ana['id']}", headers=ana["headers"]).json() == []


def test_chat_con_asistente_ajeno_no_llama_a_openai(client, ana, bruno, asistente_ana, monkeypatch):
    from app.services import chat_ia

    def no_debe_llamarse(*a, **k):
        raise AssertionError("Se llamó a OpenAI con un asistente ajeno")

    monkeypatch.setattr(chat_ia.client.chat.completions, "create", no_debe_llamarse)
    r = client.post(f"/api/chat/{asistente_ana}", json={"mensaje": "hola"}, headers=bruno["headers"])
    assert r.status_code == 404


@pytest.mark.parametrize("ruta", ["/tareas", "/notas", "/asistentes"])
def test_asignacion_masiva_id_usuario_ignorado(client, ana, bruno, ruta):
    cuerpo = {"id_usuario": bruno["id"], "titulo": "t", "contenido": "c", "nombre": "n"}
    r = client.post(ruta, json=cuerpo, headers=ana["headers"])
    assert r.status_code == 200, r.text
    assert r.json()["id_usuario"] == ana["id"]


def test_validacion_de_valores_permitidos(client, ana):
    r = client.post("/tareas", json={"titulo": "t", "prioridad": "urgentisima"}, headers=ana["headers"])
    assert r.status_code == 422
