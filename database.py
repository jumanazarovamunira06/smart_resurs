import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./resurs.sqlite3")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

Session = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db_session = Session()
    try:
        yield db_session
    finally:
        db_session.close()
