"""Запуск API з міграціями та необов’язковими демонстраційними даними."""

import argparse
import uvicorn

from .config import get_settings
from .setup_db import initialize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    settings = get_settings()
    initialize(args.demo)
    uvicorn.run(
        "online_store.api:app",
        host=args.host,
        port=settings.app_port,
        log_level=settings.log_level.lower(),
        access_log=settings.app_env != "production",
    )


if __name__ == "__main__":
    main()
