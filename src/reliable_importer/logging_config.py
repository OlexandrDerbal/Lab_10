import logging
from collections.abc import Iterator
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler

from .models import Config


@contextmanager
def open_log(cfg: Config) -> Iterator[logging.Logger]:
    cfg.log.parent.mkdir(parents=True, exist_ok=True)
    log = logging.Logger("import", level=cfg.level)
    handler = RotatingFileHandler(cfg.log, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    log.addHandler(handler)
    try:
        yield log
    finally:
        log.removeHandler(handler)
        handler.close()
