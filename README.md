# Wallet Service

A minimal wallet service with FastAPI + PostgreSQL. It supports deposits and withdrawals with **row‑level locking** and **idempotency** to be safe under concurrent requests. Everything runs in Docker; database migrations use Alembic; endpoints are covered by tests.

## Features
- **REST API**
  - `POST /api/v1/wallets/{wallet_id}/operation` — deposit / withdraw
  - `GET  /api/v1/wallets/{wallet_id}` — balance & last operation
- **Concurrency safety**
  - Row‑level lock on the wallet row (`SELECT ... FOR UPDATE`) during mutations.
- **Idempotency**
  - Header `Idempotency-Key` (string). Repeating the same request with the same key for the same wallet returns the original result and does not double‑apply the operation.
- **Alembic migrations**
  - Single migration `0001_init` creates `wallets` and `operations` with a PostgreSQL `ENUM` for operation type.
- **PEP8 + linters**
  - `black`, `isort`, `flake8`.
- **Tests**
  - Pytest + httpx async client; includes concurrent withdraw case.

## Stack
- Python 3.12
- FastAPI + SQLAlchemy (async) + asyncpg
- PostgreSQL 16 (Docker)
- Alembic
- Pytest

## Quick start (Docker Compose)

### 1) Prepare env
Create `.env` in the project root (or copy `.env.example`):

```
POSTGRES_DB=wallets
POSTGRES_USER=wallet
POSTGRES_PASSWORD=walletpass
POSTGRES_PORT=5432
POSTGRES_HOST=db

# used by the app
DATABASE_URL=postgresql+asyncpg://wallet:walletpass@db:5432/wallets
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=false
```

### 2) Start DB
```bash
docker compose up -d db
```

### 3) Run migrations & tests (one‑shot container)
```bash
docker compose run --rm -v "$PWD":/app -w /app api sh -lc "alembic upgrade head && pytest -q -vv"
```

### 4) Run the API (local dev)
```bash
docker compose up api
# FastAPI will be available on http://localhost:8000
# OpenAPI docs: http://localhost:8000/docs
```

## REST API

### Get balance
```
GET /api/v1/wallets/{wallet_id}
```
**200 OK**
```json
{
  "wallet_id": "8a2e2a6d-06c8-4e87-8810-59b5e3f7b2a7",
  "balance": 0,
  "last_operation": null
}
```

- If a wallet doesn't exist, it is **created** with zero balance.

### Apply operation
```
POST /api/v1/wallets/{wallet_id}/operation
Headers:
  Idempotency-Key: <optional string>
Body:
{
  "operation_type": "DEPOSIT" | "WITHDRAW",
  "amount": 1000
}
```
**201 Created** (new operation) or **200 OK** (idempotent repeat)
```json
{
  "wallet_id": "8a2e2a6d-06c8-4e87-8810-59b5e3f7b2a7",
  "balance": 1000,
  "operation": {
    "id": "b6929d8e-8ae2-40d1-b4dc-5b0a3d4b8e0e",
    "operation_type": "DEPOSIT",
    "amount": 1000,
    "idempotency_key": "k-dep-1",
    "created_at": "2025-08-27T12:00:00Z"
  }
}
```

**Errors**
- `400 Bad Request` — invalid amount, withdraw leads to negative balance, etc.

## Concurrency model
- For every `POST /operation`, the service opens a DB transaction and executes
  `SELECT ... FROM wallets WHERE id = :wallet_id FOR UPDATE`
  to lock the wallet row until the transaction commits. This ensures concurrent operations on the same wallet are serialized.
- Idempotency is ensured with a unique constraint `(wallet_id, idempotency_key)` and a lookup before creating a new operation.

## Development

### Code style
```bash
docker compose run --rm -v "$PWD":/app -w /app api sh -lc "black . && isort . && flake8"
```

### Migrations
Generate (if you change models):
```bash
docker compose run --rm -v "$PWD":/app -w /app api sh -lc "alembic revision -m 'your message'"
```
Apply:
```bash
docker compose run --rm -v "$PWD":/app -w /app api sh -lc "alembic upgrade head"
```

### Running tests
```bash
docker compose run --rm -v "$PWD":/app -w /app api sh -lc "pytest -q -vv"
```

## Project layout
```
app/
  api.py        # FastAPI router (endpoints)
  main.py       # ASGI app
  db.py         # async engine/session factory
  models.py     # SQLAlchemy models
  schemas.py    # Pydantic models (v2)
  crud.py       # DB logic with row-level locking & idempotency
alembic/
  env.py
  versions/
    0001_init.py
tests/
  conftest.py
  test_wallet.py
docker-compose.yml
pyproject.toml / requirements.txt
```

## Notes
- FastAPI lifespan/shutdown handlers may show a deprecation warning; it's harmless in this exercise.
- The service is intentionally compact and focused on the core requirements of the assignment.
