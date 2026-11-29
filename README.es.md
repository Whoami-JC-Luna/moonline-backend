# MoonLine — Backend

[English](README.md) · **Español**

API REST de MoonLine: asistentes virtuales con IA que conocen las notas, tareas, eventos y documentos de cada usuario.

**Stack:** Python 3.13+ · FastAPI · SQLAlchemy 2 · MySQL 8 · Pydantic v2 · JWT (PyJWT) · Argon2id · OpenAI

> **Sobre este repositorio:** es una copia limpia del proyecto, publicada para mostrarlo. El desarrollo se hizo
> en un repositorio privado, por eso el historial empieza en la versión actual. Este repositorio contiene la API
> REST; el frontend y la configuración de despliegue (Docker) están en repositorios privados.

## Qué hace MoonLine

<img src="docs/img/chat.webp" alt="Chat con un asistente que responde usando las tareas y eventos del usuario" />

MoonLine es un espacio personal organizado alrededor de asistentes con IA. Cada usuario crea sus propios
asistentes y organiza su información alrededor de ellos; al chatear con un asistente, este responde usando esa
información como contexto. Esta API da servicio a toda la aplicación:

- **Asistentes con personalidad propia.** El usuario crea los asistentes que necesite (estudios, trabajo, vida
  personal…) y define cómo debe hablar cada uno mediante un prompt de personalidad.
- **Notas, tareas y eventos.** Notas de texto libre; tareas con prioridad, estado (pendiente, en progreso,
  completada) y fecha límite; eventos de calendario con fecha y hora. Cada elemento puede ir ligado a un
  asistente o quedar suelto.
- **Documentos privados.** PDF, imágenes, texto, Markdown, CSV y documentos de Office/LibreOffice asociados a un
  asistente, que solo puede descargar su dueño.
- **Chat con IA con contexto.** Cada asistente responde conociendo sus notas, tareas, eventos y títulos de
  documentos, además de la conversación reciente.
- **Cuentas y sesiones.** Registro, inicio de sesión, cierre de sesión en un dispositivo o en todos, y cambio de
  contraseña.

<img src="docs/img/panel.webp" alt="Panel de MoonLine con asistentes, tareas, calendario, documentos y notas" />

### Qué ocurre con un mensaje del chat

1. La API comprueba que el asistente es del usuario y que le queda cuota de tokens.
2. Construye el contexto: la personalidad del asistente, sus notas, tareas, eventos y títulos de documentos
   (marcados como datos, no como instrucciones) y los últimos mensajes de la conversación.
3. Llama a OpenAI con la conexión a la base de datos ya liberada, para que una respuesta lenta no bloquee el resto
   de la API.
4. Guarda el mensaje del usuario, la respuesta y los tokens consumidos, que alimentan las cuotas diaria y mensual.

## Documentación de la API

**[Ver la documentación](https://whoami-jc-luna.github.io/moonline-backend/)**: los 33 endpoints con ejemplos de
petición, esquemas de respuesta y errores posibles. La especificación OpenAPI está en
[docs/openapi.json](docs/openapi.json).

Ambos se generan desde el código (`python scripts/generar_docs.py`) y un test falla si no coinciden con la API.

## Seguridad

La API se ha diseñado siguiendo **OWASP API Security Top 10 (2023)**, **OWASP Top 10:2025**,
**OWASP Top 10 for LLM (2025)** y **NIST SP 800-63B-4**, y se ha clasificado con **MITRE CWE / ATT&CK**.
El detalle de cada control, dónde está en el código y qué test lo verifica está en **[SECURITY.md](SECURITY.md)**.

En resumen:

- Autenticación JWT en todos los endpoints de datos y autorización por propietario en cada objeto (anti-BOLA).
- Sesiones revocables: token de acceso de 15 minutos y refresh token rotatorio en cookie `HttpOnly`, con detección de reutilización. Logout, logout de todas las sesiones y cambio de contraseña invalidan los tokens al momento.
- Contraseñas con Argon2id y política NIST SP 800-63B-4 (mínimo 15 caracteres, contraseñas filtradas vía Have I Been Pwned, sin reglas de composición).
- Fuerza bruta frenada sin bloquear cuentas (nadie puede dejar fuera a otro usuario): espera creciente por email + IP, CAPTCHA de Cloudflare Turnstile ante ataques distribuidos y límite por IP.
- Ficheros privados: lista blanca de tipos, comprobación de contenido, nombres aleatorios y descarga solo para el propietario.
- Chat con IA con cuotas de tokens, límites de tamaño y mitigación de inyección de prompts.
- CORS restringido, cabeceras de seguridad, errores sin información interna y log de eventos de seguridad.
- CI en Python 3.13 y 3.14 con tests, tipos (mypy), SAST (bandit), auditoría de dependencias (pip-audit) y detección de secretos (gitleaks), con las actions fijadas por SHA.

## Estructura

```
app/
├── main.py              # app, middlewares de seguridad, gestión de errores
├── core/
│   ├── config.py        # configuración leída del .env
│   ├── security.py      # Argon2id + JWT
│   ├── politica_password.py   # política NIST SP 800-63B-4
│   ├── fuerza_bruta.py  # espera por email + IP y CAPTCHA por cuenta
│   ├── rate_limit.py    # límite de peticiones por IP
│   └── logging_config.py
├── db/session.py        # conexión y sesión por petición
├── models/              # modelos SQLAlchemy (tablas)
├── schemas/             # esquemas Pydantic (validación de entrada y salida)
├── api/
│   ├── deps.py          # usuario autenticado
│   ├── permisos.py      # autorización por propietario
│   ├── documentacion.py # descripción y errores comunes de la documentación OpenAPI
│   └── routes/          # un router por recurso
└── services/            # lógica de negocio (sesiones, CAPTCHA, chat IA, almacenamiento de ficheros)
docs/                    # documentación de la API generada (Redoc + OpenAPI) y capturas
migraciones/             # esquema.sql (base de datos nueva) y migraciones para una existente
scripts/                 # generación de la documentación y del esquema SQL
tests/                   # tests con pytest (SQLite temporal, sin MySQL ni OpenAI)
```

## Puesta en marcha

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # y rellenar DATABASE_URL, JWT_SECRET y OPENAI_API_KEY
mysql -u USUARIO -p NOMBRE_BD < migraciones/esquema.sql
uvicorn app.main:app --reload
```

Documentación interactiva (Swagger): <http://localhost:8000/docs>. Para probar los endpoints protegidos,
pulsa **Authorize** e introduce tu email (en *username*) y tu contraseña.

## Tests y calidad

```bash
pytest                          # tests funcionales y de seguridad
ruff check .                    # linter
mypy app                        # comprobación de tipos
bandit -r app                   # análisis estático de seguridad
pip-audit -r requirements.txt   # vulnerabilidades en dependencias
locust -f tests/carga/locustfile.py --host http://localhost:8000   # pruebas de carga
```

Para activar las comprobaciones antes de cada commit (incluida la detección de secretos):

```bash
pip install pre-commit && pre-commit install
```

## Licencia

Proyecto original que empezó como proyecto final del ciclo de Desarrollo de Aplicaciones Web (DAW) y que sigo
desarrollando. Todos los derechos reservados: el código se publica solo para consulta. Consulta la [LICENCIA](LICENSE).
