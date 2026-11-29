# Gestione Finanze – Backend

API in FastAPI + PostgreSQL per la webapp di gestione delle finanze personali.

## Requisiti

- Python 3.12 o superiore
- Docker con Docker Compose (l'utente deve essere nel gruppo `docker`)

## Avvio in cinque passi

Tutti i comandi si lanciano dalla cartella `BackEnd/`.

### 1. Ambiente virtuale e dipendenze

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Variabili d'ambiente

```bash
cp .env.example .env
```

Apri `.env` e sostituisci `cambiami` con una password vera, in tutte e tre le righe.

### 3. Database con Docker

```bash
docker compose up -d
docker compose ps
```

Al primo avvio vengono creati due database: `gestione_finanze` (app) e `gestione_finanze_test` (test).

### 4. Schema del database

```bash
docker compose exec -T db psql -U finanze -d gestione_finanze < DB_gestione_finanze.sql
```

Il database dei test non va caricato a mano: lo ricreano i test a ogni esecuzione.

### 5. Server e test

```bash
fastapi dev app/main.py
```

- API: http://127.0.0.1:8000/salute
- Documentazione: http://127.0.0.1:8000/docs

```bash
pytest
```

## Ricreare il database da zero

Se `DB_gestione_finanze.sql` cambia:

```bash
docker compose exec db psql -U finanze -d gestione_finanze -c "DROP SCHEMA IF EXISTS gestione_finanze CASCADE;"
docker compose exec -T db psql -U finanze -d gestione_finanze < DB_gestione_finanze.sql
```
