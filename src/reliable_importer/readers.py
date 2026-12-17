import csv
from collections.abc import Generator
from pathlib import Path

from .dataset import HEADER
from .exceptions import InputError

Row = tuple[int, dict[str, str]]


def read_rows(path: Path) -> Generator[Row, None, None]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True, restval="", restkey="_extra")
            if reader.fieldnames != HEADER:
                raise InputError("Неправильний заголовок CSV")
            for row in reader:
                yield reader.line_num, row
    except FileNotFoundError as error:
        raise InputError(f"Не знайдено {path.name}") from error
    except (OSError, UnicodeError, csv.Error) as error:
        raise InputError(f"Помилка читання {path.name}") from error
