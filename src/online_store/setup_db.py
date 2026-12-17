"""Встановлення схеми без залежності від каталогу вихідного коду."""

import argparse
from alembic import command
from alembic.config import Config
from sqlalchemy import select

from online_store.config import get_settings
from store_db.database import engine_for, sessions
from store_db.main import seed
from store_db.models import Category


def initialize(demo: bool = False) -> None:
    settings = get_settings()
    settings.path.parent.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    cfg.set_main_option("script_location", "online_store:migrations")
    command.upgrade(cfg, "head")
    if demo:
        engine = engine_for(settings.path)
        try:
            with sessions(engine).begin() as session:
                if session.scalar(select(Category.id).limit(1)) is None:
                    seed(session)
        finally:
            engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Заповнити порожній каталог")
    initialize(parser.parse_args().demo)


if __name__ == "__main__":
    main()
