import json
import os
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import IO

from domain_app.models import InventoryItem

from .exceptions import ExportError


@contextmanager
def atomic_output(target: Path) -> Iterator[IO[str]]:
    temp: Path | None = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            "w", encoding="utf-8", dir=target.parent, suffix=".tmp", delete=False
        ) as file:
            temp = Path(file.name)
            yield file.file
            file.flush()
            os.fsync(file.fileno())
        temp.replace(target)
    except OSError as error:
        raise ExportError(f"Не вдалося записати {target.name}") from error
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def serialize(item: InventoryItem) -> dict[str, str | int]:
    p = item.product
    return {
        "product_id": p.id,
        "name": p.name,
        "category": p.category.name,
        "price": f"{p.price.amount:.2f}",
        "quantity": item.quantity,
    }


def export(items: Iterable[InventoryItem], target: Path) -> int:
    count = 0
    with atomic_output(target) as file:
        file.write("[")
        for item in items:
            file.write(",\n" if count else "\n")
            json.dump(serialize(item), file, ensure_ascii=False)
            count += 1
        file.write("\n]\n")
    return count
