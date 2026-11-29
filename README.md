# MoonLine — Backend

**English** · [Español](README.es.md)

REST API for MoonLine: AI virtual assistants that know each user's notes, tasks, events and documents.

**Stack:** Python 3.13+ · FastAPI · SQLAlchemy 2 · MySQL 8 · Pydantic v2 · JWT (PyJWT) · Argon2id · OpenAI

> **About this repository:** this is a clean copy of the project, published to showcase it. Development took
> place in a private repository, so the history here starts from the current version. This repository contains
> the REST API; the frontend and the deployment setup (Docker) live in private repositories.
>
> The codebase, the API documentation and [SECURITY.md](SECURITY.md) are written in Spanish.

## What MoonLine does

<img src="docs/img/chat.webp" alt="Chatting with an assistant that answers using the user's tasks and events" />

MoonLine is a personal workspace built around AI assistants. Each user creates their own assistants and organizes
their information around them; when they chat with an assistant, it answers using that information as context.
This API powers the whole app:

- **Assistants with their own personality.** Users create as many assistants as they need (studies, work,
  personal life…) and define how each one should talk through a personality prompt.
- **Notes, tasks and events.** Free-text notes; tasks with priority, status (pending, in progress, done) and due
  date; calendar events with date and time. Each item can be linked to an assistant or kept on its own.
- **Private documents.** PDF, images, text, Markdown, CSV and Office/LibreOffice files attached to an assistant,
  downloadable only by their owner.
- **AI chat with context.** Each assistant answers knowing its notes, tasks, events and document titles, plus the
  recent conversation.
- **Accounts and sessions.** Sign-up, login, logout from one or every device, and password change.

<img src="docs/img/panel.webp" alt="MoonLine dashboard with assistants, tasks, calendar, documents and notes" />

### How a chat message is handled

1. The API checks that the assistant belongs to the user and that they still have token quota left.
2. It builds the context: the assistant's personality, its notes, tasks, events and document titles (marked as
   data, not instructions) and the last messages of the conversation.
3. It calls OpenAI with the database connection already released, so a slow answer doesn't block the rest of the API.
4. It stores the user's message, the reply and the tokens used, which feed the daily and monthly quotas.

## API documentation

**[View the documentation](https://whoami-jc-luna.github.io/moonline-backend/)**: all 33 endpoints with request
examples, response schemas and possible errors. The OpenAPI specification is in [docs/openapi.json](docs/openapi.json).

Both are generated from the code (`python scripts/generar_docs.py`), and a test fails if they drift from the API.

## Security

The API was designed against the **OWASP API Security Top 10 (2023)**, the **OWASP Top 10:2025**, the
**OWASP Top 10 for LLM Applications (2025)** and **NIST SP 800-63B-4**, and mapped to **MITRE CWE / ATT&CK**.
[SECURITY.md](SECURITY.md) details every control, where it lives in the code and which test verifies it.

Highlights:

- JWT authentication on every data endpoint and per-object ownership checks (anti-BOLA).
- Revocable sessions: 15-minute access tokens and rotating refresh tokens in an `HttpOnly` cookie, with reuse detection. Logout, logout from all devices and password changes invalidate tokens immediately.
- Argon2id password hashing and a NIST SP 800-63B-4 policy (15-character minimum, breached-password check via Have I Been Pwned, no composition rules).
- Brute-force protection without account lockout, so nobody can lock another user out: growing delays per email + IP, a Cloudflare Turnstile CAPTCHA against distributed attacks, and per-IP rate limiting.
- Private file storage: allow-listed types, content sniffing, random file names and owner-only downloads.
- AI chat with token quotas, size limits and prompt-injection mitigation.
- Restricted CORS, security headers, error responses without internal details and a security event log.
- CI on Python 3.13 and 3.14 with tests, type checking (mypy), SAST (bandit), dependency auditing (pip-audit) and secret scanning (gitleaks), with actions pinned by commit SHA.

## Project layout

```
app/
├── main.py              # app, security middlewares, error handling
├── core/
│   ├── config.py        # settings loaded from .env
│   ├── security.py      # Argon2id + JWT
│   ├── politica_password.py   # NIST SP 800-63B-4 password policy
│   ├── fuerza_bruta.py  # per email + IP delays and per-account CAPTCHA
│   ├── rate_limit.py    # per-IP rate limiting
│   └── logging_config.py
├── db/session.py        # database connection and per-request session
├── models/              # SQLAlchemy models (tables)
├── schemas/             # Pydantic schemas (input and output validation)
├── api/
│   ├── deps.py          # authenticated user
│   ├── permisos.py      # ownership-based authorization
│   ├── documentacion.py # OpenAPI description and shared error responses
│   └── routes/          # one router per resource
└── services/            # business logic (sessions, CAPTCHA, AI chat, file storage)
docs/                    # generated API documentation (Redoc + OpenAPI) and screenshots
migraciones/             # esquema.sql (new database) and migrations for an existing one
scripts/                 # documentation and SQL schema generation
tests/                   # pytest suite (temporary SQLite, no MySQL or OpenAI needed)
```

## Getting started

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # then fill in DATABASE_URL, JWT_SECRET and OPENAI_API_KEY
mysql -u USER -p DATABASE_NAME < migraciones/esquema.sql
uvicorn app.main:app --reload
```

Interactive documentation (Swagger): <http://localhost:8000/docs>. To try the protected endpoints, click
**Authorize** and enter your email (as *username*) and password.

## Tests and quality

```bash
pytest                          # functional and security tests
ruff check .                    # linter
mypy app                        # type checking
bandit -r app                   # static security analysis
pip-audit -r requirements.txt   # dependency vulnerabilities
locust -f tests/carga/locustfile.py --host http://localhost:8000   # load testing
```

To run the checks before every commit (including secret scanning):

```bash
pip install pre-commit && pre-commit install
```

## License

Original project started as the final project of the Web Application Development vocational degree (DAW) and still
in active development. All rights reserved: the code is published for viewing only. See [LICENSE](LICENSE).
