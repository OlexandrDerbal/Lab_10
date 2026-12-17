"""Порівняння пошуку останнього коду в списку та словнику."""

from decimal import Decimal
from statistics import median
from timeit import repeat

from .models import Product
from .processors import linear, make_index

SIZES = (1_000, 10_000, 100_000)


def measure(n: int) -> tuple[float, float, float]:
    items = [Product(f"Товар {i}", "Тест", Decimal("1"), 1) for i in range(1, n + 1)]
    index = make_index(items)
    assert linear(items, n) is index.get(n) is items[-1]
    scans = repeat(lambda: linear(items, n), number=20, repeat=7)
    lookups = repeat(lambda: index.get(n), number=100_000, repeat=7)
    builds = repeat(lambda: make_index(items), number=3, repeat=7)
    return (median(scans) * 1e6 / 20, median(lookups) * 1e6 / 100_000, median(builds) * 1e3 / 3)


if __name__ == "__main__":
    print("Записів     list, мкс     dict, мкс    Індекс, мс")
    for size in SIZES:
        scan, lookup, build = measure(size)
        print(f"{size:7} {scan:13.3f} {lookup:13.4f} {build:13.4f}")
