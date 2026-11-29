# Personal Finance Manager – Backend

FastAPI + PostgreSQL API for the personal finance web app.

## Requirements

- Python 3.12 or later
- Docker with Docker Compose (your user must be in the `docker` group)

## Getting started in five steps

Run every command from the `BackEnd/` folder.

### 1. Virtual environment and dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment variables

```bash
cp .env.example .env
```

Open `.env` and replace `changeme` with a real password on all three lines.

### 3. Database with Docker

```bash
docker compose up -d
docker compose ps
```

On first startup two databases are created: `gestione_finanze` (app) and `gestione_finanze_test` (tests).

### 4. Database schema

```bash
docker compose exec -T db psql -U finanze -d gestione_finanze < DB_gestione_finanze.sql
```

The test database does not need to be loaded by hand: the tests recreate it on every run.

### 5. Server and tests

```bash
fastapi dev app/main.py
```

- API: http://127.0.0.1:8000/salute
- Docs: http://127.0.0.1:8000/docs

```bash
pytest
```

## Recreating the database from scratch

If `DB_gestione_finanze.sql` changes:

```bash
docker compose exec db psql -U finanze -d gestione_finanze -c "DROP SCHEMA IF EXISTS gestione_finanze CASCADE;"
docker compose exec -T db psql -U finanze -d gestione_finanze < DB_gestione_finanze.sql
```
