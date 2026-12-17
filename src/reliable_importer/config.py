import os
from pathlib import Path
from typing import Any

import yaml

from .exceptions import ConfigError
from .models import Config, Policy


def section(data: Any, keys: str, label: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ConfigError(f"{label}: очікувався словник")
    expected = set(keys.split())
    if set(data) != expected:
        raise ConfigError(f"{label}: перевірте ключі {keys}")
    return data


def validate_config(raw: object, path: Path) -> Config:
    data = section(raw, "version input output processing logging", "YAML")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ConfigError("Потрібна версія схеми 1")
    p = section(data["processing"], "minimum_stock skip_invalid categories", "processing")
    stock, skip = p["minimum_stock"], p["skip_invalid"]
    override = os.getenv("STORE_MIN_STOCK")
    if override is not None:
        try:
            stock = int(override)
        except ValueError as error:
            raise ConfigError("STORE_MIN_STOCK: потрібне ціле число") from error
    if type(stock) is not int or stock < 0:
        raise ConfigError("minimum_stock: потрібне ціле число від нуля")
    if type(skip) is not bool:
        raise ConfigError("skip_invalid: потрібно true або false")
    names = p["categories"]
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(n, str) and n.strip() for n in names)
    ):
        raise ConfigError("Потрібен список непорожніх категорій")
    categories = tuple(n.strip() for n in names)
    if len({n.casefold() for n in categories}) != len(names):
        raise ConfigError("Повторена категорія")
    level = section(data["logging"], "level path", "logging")["level"]
    if level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        raise ConfigError("Хибний рівень журналу")
    paths = []
    for key, suffix in zip(("input", "output", "logging"), (".csv", ".json", ".log")):
        fields = "path level" if key == "logging" else "path"
        name = section(data[key], fields, key)["path"]
        if not isinstance(name, str) or not name.lower().endswith(suffix):
            raise ConfigError(f"{key}: потрібен шлях із закінченням {suffix}")
        paths.append((path.parent / name).resolve())
    if len(set(paths + [path.resolve()])) != 4:
        raise ConfigError("Шляхи файлів збігаються")
    return Config(paths[0], paths[1], paths[2], level, Policy(stock, skip, categories))


def load_config(path: Path) -> Config:
    try:
        with path.open(encoding="utf-8") as file:
            raw = yaml.safe_load(file)
        return validate_config(raw, path)
    except yaml.YAMLError as error:
        raise ConfigError("Помилка синтаксису YAML") from error
    except (OSError, ValueError, RuntimeError) as error:
        raise ConfigError(f"Перевірте файл і шляхи: {path}") from error
