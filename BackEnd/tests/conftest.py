import os
from datetime import date
from pathlib import Path

import pytest
from app.database import get_db
from app.main import app
from app.modelli import CategoryDB, CurrentAccountDB, UserDB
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


def recreate_db():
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
    recreate_db()
    app.dependency_overrides[get_db] = get_db_test
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def db():
    recreate_db()
    yield from get_db_test()


@pytest.fixture()
def user(db):
    user = UserDB(
        name="Andrea",
        surname="Gialli",
        date_of_birth=date(2005, 1, 3),
        email="andrea@esmpio.com",
        password_hash="$jfafakjfdalkfjaj",
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture()
def account(db, user):
    account = CurrentAccountDB(users_id=user.id, name="Conto di prova")
    db.add(account)
    db.commit()
    return account


@pytest.fixture()
def category(db, user):
    category = CategoryDB(users_id=user.id, name="Spesa")
    db.add(category)
    db.commit()
    return category
