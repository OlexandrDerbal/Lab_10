"""Перевірки відмов у тимчасовому каталозі."""

from typing import Any

import csv
import io
import json
import traceback
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .dataset import generate
from .exceptions import RecordValidationError
from .main import run
from .validators import integer


def chaining() -> None:
    csv_text = "student_id,name,group,grade,email\n1,Anna,PI-21,wrong,anna@example.com\n"
    row = next(csv.DictReader(io.StringIO(csv_text)))
    try:
        float(row["grade"])
    except ValueError as error:
        raise RecordValidationError("Хибний бал") from error


def show_causes() -> None:
    try:
        chaining()
    except RecordValidationError as error:
        traceback.print_exception(error, limit=-2)
    try:
        integer("abc", "ID")
    except RecordValidationError as error:
        print(f"ID: {type(error.__cause__).__name__} -> {type(error).__name__}")


def atomic(folder: Path, cfg: Path) -> None:
    target = folder / "output/products.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    old = b'[{"product_id": 999}]'
    target.write_bytes(old)
    original = json.dump
    calls = 0

    def fail_second(*args: Any, **kwargs: Any) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("Збій на другому товарі")
        original(*args, **kwargs)

    with patch("json.dump", side_effect=fail_second):
        result = run(cfg)
    logged = (folder / "logs/import.log").read_text(encoding="utf-8")
    unchanged = target.read_bytes() == old
    clean = not list(target.parent.glob("*.tmp"))
    recorded = "Збій на другому товарі" in logged
    print("Код завершення:", result)
    print("JSON без змін:", unchanged, "| Тимчасових файлів немає:", clean)
    print("Причина у журналі:", recorded)
    assert calls == 2 and result == 1 and unchanged and clean and recorded


def check_config(folder: Path, cfg: Path, text: str) -> None:
    cases = [
        ("Немає config.yaml", None, 1),
        ("Синтаксис YAML", "input: [", 1),
        ("Немає input", text.replace("input:", "other:"), 1),
        ("minimum_grade = 150", text.replace("minimum_stock: 3", "minimum_grade: 150"), 1),
        ("minimum_stock = -1", text.replace("stock: 3", "stock: -1"), 1),
        ("Немає CSV", text.replace("products.csv", "absent.csv"), 1),
        ("Нова папка", text.replace("output/", "new/"), 0),
    ]
    for label, content, expected in cases:
        if content is None:
            cfg.unlink(missing_ok=True)
        else:
            cfg.write_text(content, encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            result = run(cfg)
        print(f"{label}: код {result}")
        assert result == expected, out.getvalue()
    assert (folder / "new/products.json").is_file()


def main() -> None:
    text = """version: 1
input:
  path: data/products.csv
output:
  path: output/products.json
processing:
  minimum_stock: 3
  skip_invalid: true
  categories: [Техніка, Аксесуари, Аудіо]
logging:
  level: INFO
  path: logs/import.log
"""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = folder / "config.yaml"
        generate(folder / "data/products.csv", 6)
        path.write_text(text, encoding="utf-8")
        atomic(folder, path)
        check_config(folder, path, text)


if __name__ == "__main__":
    main()
