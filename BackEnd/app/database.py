import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(
    DATABASE_URL,
    connect_args={"options": "-c search_path=gestione_finanze,public"},
    pool_pre_ping=True,
)


class Base(DeclarativeBase):
    pass


def get_db():
    with Session(engine) as db:
        yield db
