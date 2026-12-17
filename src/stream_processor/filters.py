"""Відбір без проміжних списків."""

from collections.abc import Iterable, Iterator

from .parsers import Item


def select(items: Iterable[Item], category: str = "", limit: int | None = None) -> Iterator[Item]:
    key = category.strip().casefold()
    for item in items:
        if key and item.category.casefold() != key:
            continue
        if limit is None or item.quantity < limit:
            yield item


def find(items: Iterable[Item], code: int | None = None, name: str = "") -> Item | None:
    key = name.strip().casefold()
    return next(
        (p for p in items if (code is None or p.product_id == code) and key in p.name.casefold()),
        None,
    )
