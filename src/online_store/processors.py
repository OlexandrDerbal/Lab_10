"""Пошук, відбір, групування й упорядкування товарів."""

from collections import Counter, defaultdict
from collections.abc import Callable
from decimal import Decimal

from .models import Product

Predicate = Callable[[Product], bool]


def categories(items: list[Product]) -> set[str]:
    return {p.category.casefold() for p in items}


def group_items(items: list[Product]) -> dict[str, list[Product]]:
    groups = defaultdict(list)
    for p in items:
        groups[p.category.casefold()].append(p)
    return dict(groups)


def counts(items: list[Product]) -> Counter[str]:
    return Counter(p.category.casefold() for p in items)


def make_index(items: list[Product]) -> dict[int, Product]:
    return {code: p for code, p in enumerate(items, start=1)}


def linear(items: list[Product], code: int) -> Product | None:
    for number, product in enumerate(items, start=1):
        if number == code:
            return product
    return None


def select(items: list[Product], *rules: Predicate) -> list[Product]:
    return [p for p in items if all(rule(p) for rule in rules)]


def below(limit: int) -> Predicate:
    def check(p: Product) -> bool:
        return p.quantity < limit

    return check


def matches(**fields: str) -> Predicate:
    if fields.keys() - {"name", "category"}:
        raise ValueError("Доступні поля name і category.")

    def check(p: Product) -> bool:
        return all(getattr(p, k).casefold() == v.strip().casefold() for k, v in fields.items())

    return check


def ordered(
    items: list[Product],
    key: Callable[[Product], Decimal | int | str],
    *,
    reverse: bool = False,
) -> list[Product]:
    return sorted(items, key=key, reverse=reverse)
