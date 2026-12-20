from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


db_path = Path(__file__).resolve().with_name("history.sqlite3")
engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})


def get_db():
    with Session(engine) as session:
        try:
            yield session
        except SQLAlchemyError as exc:
            session.rollback()
            raise HTTPException(500, "Database operation failed") from exc
