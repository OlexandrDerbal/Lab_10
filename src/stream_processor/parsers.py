"""Розбір полів і перевірка товару моделлю ЛР №1."""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from decimal import Decimal

from online_store.models import Product


@dataclass
class Stats:
    total: int = 0
    malformed: int = 0
    invalid: int = 0


@dataclass(frozen=True)
class Item(Product):
    product_id: int


Fields = tuple[int, str, str, Decimal, int]


def parse(rows: Iterable[list[str]], stats: Stats) -> Iterator[Fields]:
    for row in rows:
        stats.total += 1
        if len(row) != 5:
            stats.malformed += 1
            continue
        code, name, category, price, qty = row
        if not (
            re.fullmatch(r"[0-9]{1,12}", code)
            and re.fullmatch(r"-?[0-9]{1,12}([.][0-9]{1,2})?", price)
            and re.fullmatch(r"-?[0-9]{1,10}", qty)
        ):
            stats.malformed += 1
            continue
        yield int(code), name, category, Decimal(price), int(qty)


def validate(rows: Iterable[Fields], stats: Stats) -> Iterator[Item]:
    for code, name, category, price, qty in rows:
        try:
            if code <= 0:
                raise ValueError("ID має бути додатним")
            item = Item(name, category, price, qty, code)
        except ValueError:
            stats.invalid += 1
            continue
        yield item
