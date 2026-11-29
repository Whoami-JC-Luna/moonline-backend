import pytest

from app.core.config import settings

PDF = b"%PDF-1.4\n%prueba\n"


def subir(client, usuario, id_asistente, nombre, contenido):
    return client.post(
        "/documentos/subir",
        data={"id_asistente": str(id_asistente)},
        files={"file": (nombre, contenido)},
        headers=usuario["headers"],
    )


def test_subida_y_descarga_por_el_propietario(client, ana, asistente_ana):
    r = subir(client, ana, asistente_ana, "informe.pdf", PDF)
    assert r.status_code == 200, r.text
    doc = r.json()
    assert "ruta" not in doc  # no se expone la ruta interna
    assert doc["url_archivo"] == f"/documentos/{doc['id_documento']}/archivo"

    en_disco = list(settings.UPLOAD_DIR.iterdir())
    assert len(en_disco) == 1 and "informe" not in en_disco[0].name

    archivo = client.get(doc["url_archivo"], headers=ana["headers"])
    assert archivo.status_code == 200
    assert archivo.content == PDF
    assert archivo.headers["content-type"] == "application/pdf"
    assert archivo.headers["x-content-type-options"] == "nosniff"


def test_otro_usuario_no_puede_descargar_ni_subir(client, ana, bruno, asistente_ana):
    doc = subir(client, ana, asistente_ana, "informe.pdf", PDF).json()
    assert client.get(doc["url_archivo"], headers=bruno["headers"]).status_code == 404
    assert client.delete(f"/documentos/{doc['id_documento']}", headers=bruno["headers"]).status_code == 404
    assert subir(client, bruno, asistente_ana, "intruso.pdf", PDF).status_code == 404


def test_uploads_ya_no_es_publico(client, ana, asistente_ana):
    subir(client, ana, asistente_ana, "informe.pdf", PDF)
    nombre = next(settings.UPLOAD_DIR.iterdir()).name
    assert client.get(f"/uploads/{nombre}").status_code == 404


@pytest.mark.parametrize(
    "nombre,contenido",
    [
        ("pagina.html", b"<script>alert(1)</script>"),  # XSS almacenado
        ("imagen.svg", b"<svg onload=alert(1)>"),
        ("programa.exe", b"MZ\x90\x00"),
        ("sin_extension", b"hola"),
        ("falso.pdf", b"<script>alert(1)</script>"),  # la extensión no coincide con el contenido
        ("falsa.png", PDF),
        ("binario.txt", b"\x00\x01\x02"),
    ],
)
def test_tipos_y_contenidos_no_permitidos(client, ana, asistente_ana, nombre, contenido):
    r = subir(client, ana, asistente_ana, nombre, contenido)
    assert r.status_code == 400, nombre
    assert not any(settings.UPLOAD_DIR.glob("*"))  # no queda nada en disco


def test_path_traversal_en_el_nombre(client, ana, asistente_ana):
    r = subir(client, ana, asistente_ana, "../../../etc/passwd.txt", b"contenido")
    assert r.status_code == 200
    assert r.json()["titulo"] == "passwd.txt"
    assert len(list(settings.UPLOAD_DIR.iterdir())) == 1  # todo dentro de UPLOAD_DIR


def test_limite_de_tamano(client, ana, asistente_ana, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_MAX_MB", 1)
    r = subir(client, ana, asistente_ana, "grande.pdf", PDF + b"0" * (1024 * 1024))
    assert r.status_code == 413
    assert not any(settings.UPLOAD_DIR.glob("*"))


def test_borrar_documento_elimina_el_fichero(client, ana, asistente_ana):
    doc = subir(client, ana, asistente_ana, "notas.md", "# Apuntes con tildes: áéí".encode()).json()
    assert client.delete(f"/documentos/{doc['id_documento']}", headers=ana["headers"]).status_code == 200
    assert not any(settings.UPLOAD_DIR.glob("*"))


def test_markdown_se_sirve_como_texto(client, ana, asistente_ana):
    doc = subir(client, ana, asistente_ana, "apuntes.md", b"# Hola <script>alert(1)</script>").json()
    r = client.get(doc["url_archivo"], headers=ana["headers"])
    assert r.headers["content-type"].startswith("text/plain")
