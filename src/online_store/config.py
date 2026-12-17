"""Налаштування з оточення або локального файлу .env."""
import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8",
                                      extra="ignore", hide_input_in_errors=True)
    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    database_url: str = Field(default="sqlite:///shop.sqlite3", repr=False)
    app_port: int = Field(default=8000, ge=1, le=65535)

    @field_validator("database_url")
    @classmethod
    def sqlite_file(cls, url: str) -> str:
        if not url.startswith("sqlite:///") or "?" in url:
            raise ValueError("Потрібен шлях sqlite:/// до файлу")
        if make_url(url).database in (None, "", ":memory:"):
            raise ValueError("Укажіть файл SQLite")
        return url

    @property
    def path(self) -> Path:
        return Path(str(make_url(self.database_url).database))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def setup_logging(settings: Settings) -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("online_store").setLevel(settings.log_level)
