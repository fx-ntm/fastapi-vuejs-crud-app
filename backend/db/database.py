import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL
from sqlmodel import Session, create_engine

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@lru_cache
def get_engine():
    password = os.environ.get("MYSQL_PASSWORD")
    if not password:
        raise RuntimeError("MYSQL_PASSWORD must be set in the environment or root .env file")

    url = URL.create(
        "mysql+pymysql",
        username=os.environ.get("MYSQL_USER", "appuser"),
        password=password,
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        database=os.environ.get("MYSQL_DATABASE", "fastapi-vuejs-crud-app"),
    )
    return create_engine(url, pool_pre_ping=True)


def get_session():
    with Session(get_engine()) as session:
        yield session
