from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.db.session import engine
from app.models import MensajeChat, UsoIA


@pytest.fixture
def asistente_configurado(client, ana, asistente_ana) -> int:
    client.post(
        "/configuracion-asistente",
        json={"id_asistente": asistente_ana, "prompt_personalidad": "Eres amable"},
        headers=ana["headers"],
    )
    return asistente_ana


def _respuesta(texto: str = "Hola, Ana"):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=texto))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15),
    )


def test_no_hay_conexiones_ocupadas_mientras_responde_openai(client, ana, asistente_configurado, monkeypatch):
    from app.services import chat_ia

    conexiones_durante_la_llamada = []

    def openai_lento(**kwargs):
        conexiones_durante_la_llamada.append(engine.pool.checkedout())
        return _respuesta()

    monkeypatch.setattr(chat_ia.client.chat.completions, "create", openai_lento)
    r = client.post(f"/api/chat/{asistente_configurado}", json={"mensaje": "hola"}, headers=ana["headers"])

    assert r.status_code == 200, r.text
    assert conexiones_durante_la_llamada == [0]


def test_se_guardan_mensajes_y_consumo_tras_responder(client, db, ana, asistente_configurado, monkeypatch):
    from app.services import chat_ia

    monkeypatch.setattr(chat_ia.client.chat.completions, "create", lambda **k: _respuesta("Hola, Ana"))
    client.post(f"/api/chat/{asistente_configurado}", json={"mensaje": "hola"}, headers=ana["headers"])

    mensajes = db.scalars(select(MensajeChat).order_by(MensajeChat.id_mensaje)).all()
    assert [(m.remitente, m.contenido) for m in mensajes] == [("usuario", "hola"), ("ia", "Hola, Ana")]
    assert mensajes[0].fecha <= mensajes[1].fecha
    assert db.scalars(select(UsoIA)).one().tokens_total == 15


def test_si_openai_falla_no_se_guarda_nada(client, db, ana, asistente_configurado, monkeypatch):
    from app.services import chat_ia

    def caido(**kwargs):
        raise TimeoutError("OpenAI no responde")

    monkeypatch.setattr(chat_ia.client.chat.completions, "create", caido)
    r = client.post(f"/api/chat/{asistente_configurado}", json={"mensaje": "hola"}, headers=ana["headers"])

    assert r.status_code == 502
    assert db.scalar(select(func.count()).select_from(MensajeChat)) == 0
    assert db.scalar(select(func.count()).select_from(UsoIA)) == 0
