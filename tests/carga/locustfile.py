"""Pruebas de carga.

RATE_LIMIT_ENABLED=false uvicorn app.main:app
LOCUST_EMAIL=... LOCUST_PASSWORD=... locust -f tests/carga/locustfile.py --host http://localhost:8000
"""

import os

from locust import HttpUser, between, task


class UsuarioMoonLine(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        r = self.client.post(
            "/login",
            json={"email": os.environ["LOCUST_EMAIL"], "password": os.environ["LOCUST_PASSWORD"]},
        )
        datos = r.json()
        self.client.headers["Authorization"] = f"Bearer {datos['access_token']}"
        self.id_usuario = datos["usuario"]["id_usuario"]

    @task(3)
    def notas(self):
        self.client.get("/notas")

    @task(2)
    def tareas(self):
        self.client.get(f"/tareas/usuario/{self.id_usuario}", name="/tareas/usuario/[id]")

    @task(1)
    def asistentes(self):
        self.client.get(f"/asistentes/usuario/{self.id_usuario}/con-config", name="/asistentes/usuario/[id]/con-config")
