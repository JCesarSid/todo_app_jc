# TODO App JC — Professional Task Tracking API

A production-ready REST API for personal task tracking, built with **FastAPI**, **SQLite**, **JWT authentication**, and **Docker**.

---

## Features

- **JWT Auth** — register, login, access + refresh tokens
- **Task CRUD** — create, read (with filters), update (PUT + PATCH), delete
- **Filtering** — by module, priority, status
- **Pagination** — page / page_size
- **Async** — fully async SQLAlchemy + aiosqlite
- **Migrations** — Alembic with SQLite `render_as_batch` support
- **Docker** — single `docker-compose up` gets you running
- **Tests** — 26 pytest tests with in-memory SQLite

---

## Tech Stack

| Layer        | Technology                  |
|--------------|-----------------------------|
| Framework    | FastAPI 0.115                |
| Database     | SQLite (aiosqlite)          |
| ORM          | SQLAlchemy 2.0 (async)      |
| Migrations   | Alembic                     |
| Auth         | JWT via python-jose          |
| Passwords    | bcrypt 5.x                  |
| Validation   | Pydantic v2                  |
| Container    | Docker + docker-compose      |
| Tests        | pytest + pytest-asyncio      |

---

## Project Structure

```
todo_app_jc/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── routes/
│   │       │   ├── auth.py       # /auth endpoints
│   │       │   └── tasks.py      # /tasks endpoints
│   │       └── router.py
│   ├── core/
│   │   ├── config.py             # pydantic-settings config
│   │   ├── database.py           # async engine + get_db dep
│   │   └── security.py           # JWT + bcrypt helpers
│   ├── models/
│   │   ├── user.py               # User SQLAlchemy model
│   │   └── task.py               # Task model + enums
│   ├── schemas/
│   │   ├── user.py               # Request/response schemas
│   │   └── task.py
│   ├── services/
│   │   ├── auth.py               # Business logic for auth
│   │   └── task.py               # Business logic for tasks
│   └── main.py                   # FastAPI app entry point
├── alembic/                      # DB migrations
├── tests/
│   ├── conftest.py               # Fixtures (in-memory DB)
│   ├── test_auth.py              # Auth endpoint tests
│   └── test_tasks.py             # Task endpoint tests
├── .env                          # Local secrets (gitignored)
├── .env.example                  # Template for secrets
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start

### With Docker (recommended)

```bash
# 1. Clone and enter the project
cd /home/juliorasp/Projects/todo_app_jc

# 2. Copy and customize the environment file
cp .env.example .env
# Edit .env — especially SECRET_KEY

# 3. Start the API
docker-compose up --build

# API is now running at http://localhost:8000
# Swagger UI: http://localhost:8000/docs
```

### Local Development

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install uv
uv pip install -e ".[dev]"

# 3. Set up the database
mkdir -p data
alembic upgrade head

# 4. Run the server
uvicorn app.main:app --reload --port 8000
```

---

## API Endpoints

### Authentication

| Method | Endpoint                  | Description                    |
|--------|---------------------------|--------------------------------|
| POST   | `/api/v1/auth/register`   | Register a new user            |
| POST   | `/api/v1/auth/login`      | Login → access + refresh token |
| POST   | `/api/v1/auth/refresh`    | Refresh access token           |

### Tasks

All task endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint                  | Description                              |
|--------|---------------------------|------------------------------------------|
| POST   | `/api/v1/tasks`           | Create a task                            |
| GET    | `/api/v1/tasks`           | List tasks (filter + paginate)           |
| GET    | `/api/v1/tasks/{id}`      | Get a single task                        |
| PUT    | `/api/v1/tasks/{id}`      | Full update (any fields)                 |
| PATCH  | `/api/v1/tasks/{id}`      | Partial update (hours, notes, status)    |
| DELETE | `/api/v1/tasks/{id}`      | Delete a task                            |
| GET    | `/health`                 | Health check                             |

### Filter Parameters (GET /api/v1/tasks)

| Param       | Type     | Example           |
|-------------|----------|-------------------|
| `module`    | string   | `?module=Auth`    |
| `priority`  | enum     | `?priority=high`  |
| `status`    | enum     | `?status=todo`    |
| `page`      | int      | `?page=2`         |
| `page_size` | int      | `?page_size=10`   |

---

## Task Model

| Field                 | Type     | Description                                     |
|-----------------------|----------|-------------------------------------------------|
| `id`                  | int      | Auto-generated primary key                      |
| `user_id`             | int      | Owner (set automatically from JWT)              |
| `description`         | string   | Task description                                |
| `module`              | string   | Feature area / module name                      |
| `estimation_hours`    | float    | Planned hours                                   |
| `actual_working_hours`| float    | Hours actually logged                           |
| `points`              | int      | Story points                                    |
| `priority`            | enum     | `low` / `medium` / `high` / `critical`          |
| `difficulty`          | enum     | `easy` / `medium` / `hard` / `expert`           |
| `status`              | enum     | `todo` / `in_progress` / `in_review` / `done` / `cancelled` |
| `notes`               | string?  | Free-form notes and comments                    |
| `created_at`          | datetime | Auto-set on creation                            |
| `updated_at`          | datetime | Auto-updated on change                          |

---

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=app --cov-report=term-missing
```

---

## Generating a New Migration

After changing models:

```bash
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

---

## Environment Variables

| Variable                      | Default                                | Description                    |
|-------------------------------|----------------------------------------|--------------------------------|
| `SECRET_KEY`                  | *(required)*                           | JWT signing secret (32+ chars) |
| `DATABASE_URL`                | `sqlite+aiosqlite:///./data/todo.db`   | Database connection string     |
| `ALGORITHM`                   | `HS256`                                | JWT algorithm                  |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30`                                   | Access token lifetime          |
| `REFRESH_TOKEN_EXPIRE_DAYS`   | `7`                                    | Refresh token lifetime         |
| `DEBUG`                       | `false`                                | Enable SQL echo logging        |

Generate a strong secret key:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```
http://127.0.0.1:8000/docs

curl -X GET http://127.0.0.1:8000/api/v1/tasks

curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "juliorasp",
    "email": "julio.cesar.skcel@gmail.com",
    "password": "@Celrevo13974"
  }'

  curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "juliorasp",
    "password": "@Celrevo13974"
  }'

  "access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidHlwZSI6ImFjY2VzcyIsImV4cCI6MTc5MjgxNTgyNn0.YVyqFNvkm1GYCm2syXLhlJGifgPvNGvjncqSVT9NOzo","refresh_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidHlwZSI6InJlZnJlc2giLCJleHAiOjE3OTM0MTg4MjZ9.Pfcql74KBstJLoojMIcxUvS-8FOJhrR5Xi-pEROOQY0","token_type":"bearer"

  curl -X GET http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidHlwZSI6ImFjY2VzcyIsImV4cCI6MTc5MzU4OTI2OH0.rt1YJ1siWxtgQoZlytxaT7giPyeXZttd63NiASENYko" \
  -H "Content-Type: application/json" | jq .

  curl -X GET http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidHlwZSI6ImFjY2VzcyIsImV4cCI6MTc5MjgxNTgyNn0.YVyqFNvkm1GYCm2syXLhlJGifgPvNGvjncqSVT9NOzo","refresh_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidHlwZSI6InJlZnJlc2giLCJleHAiOjE3OTM0MTg4MjZ9.Pfcql74KBstJLoojMIcxUvS-8FOJhrR5Xi-pEROOQY0"

  USERTEST
  test@gmail.com
  @Julio12345