import os
from pathlib import Path

import pytest
from app.database import get_db
from app.main import app
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

load_dotenv()

TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
PATH_FILE = Path(__file__)
PATH_SQL_DB = PATH_FILE.parent.parent / "DB_gestione_finanze.sql"

engine_test = create_engine(
    TEST_DATABASE_URL,
    connect_args={"options": "-c search_path=gestione_finanze,public"},
    pool_pre_ping=True,
)


def get_db_test():
    with Session(engine_test) as db:
        yield db


def ricrea_db():
    script_sql_db = PATH_SQL_DB.read_text(encoding="UTF-8")

    connection = engine_test.raw_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DROP SCHEMA IF EXISTS gestione_finanze CASCADE;")
        cursor.execute(script_sql_db)
        connection.commit()
    finally:
        connection.close()


@pytest.fixture()
def client():
    ricrea_db()
    app.dependency_overrides[get_db] = get_db_test
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def db():
    ricrea_db()
    yield from get_db_test()
