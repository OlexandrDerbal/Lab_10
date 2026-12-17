"""Публічна точка запуску сервера з установленого пакета."""

from store_api.api import app, create_app

__all__ = ["app", "create_app"]
