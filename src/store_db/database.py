import sqlite3
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, URL, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from online_store.config import get_settings

DB = get_settings().path


def configure(conn: sqlite3.Connection, record: Any) -> None:
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("fold", 1, str.casefold, deterministic=True)


def engine_for(path: Path = DB) -> Engine:
    url = URL.create("sqlite", database=str(path.resolve()))
    engine = create_engine(url)
    event.listen(engine, "connect", configure)
    return engine


def sessions(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)
