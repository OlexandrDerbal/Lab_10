"""Незмінний знімок каталогу. Усі суми в копійках."""

from operator import attrgetter
from random import Random
from typing import NamedTuple

from online_store.data import SAMPLE


class Item(NamedTuple):
    name: str
    category: str
    price: int
    quantity: int


Catalog = tuple[Item, ...]


def generate(size: int) -> Catalog:
    rng = Random(309)
    return tuple(
        Item(f"{name} {i}", category, rng.randint(100, 200000), rng.randint(0, 100))
        for i in range(size)
        for name, category, _, _ in [SAMPLE[i % len(SAMPLE)]]
    )


def stock(rows: Catalog) -> int:
    total = 0
    for p in rows:
        total += p.price * p.quantity
    return total


def reprice(rows: Catalog) -> list[int]:
    prices = []
    for p in rows:
        prices.append((p.price * 105 + 50) // 100)
    return prices


def statistics(rows: Catalog) -> dict[str, tuple[int, int]]:
    result: dict[str, tuple[int, int]] = {}
    for p in rows:
        units, value = result.get(p.category, (0, 0))
        result[p.category] = (units + p.quantity, value + p.price * p.quantity)
    return result


def search(rows: Catalog, query: str = "миша") -> list[Item]:
    key = query.casefold()
    return [p for p in rows if key in p.name.casefold()]


def sort_price(rows: Catalog) -> list[Item]:
    return sorted(rows, key=attrgetter("price"))
