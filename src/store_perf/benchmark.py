"""Запуск із кореня проєкту: python -m store_perf.benchmark."""

import csv
from collections.abc import Callable
from timeit import repeat

from .cache import Report
from .catalog import generate, reprice, search, sort_price, statistics, stock
from .measure import measure
from .parallel import parallel, processes, race, threaded
from .profile import OUT


def run(size: int) -> list[list[object]]:
    import numpy as np
    from .vector import changed, columns, value

    rows = generate(size)
    results: list[list[object]] = []
    base: dict[str, float] = {}

    def record(
        op: str, method: str, workers: int, fn: Callable[[], object], expected: object
    ) -> None:
        times, avg, peak = measure(fn, expected)
        if method == "Python":
            base[op] = avg
        speedup = base[op] / avg
        results.append([size, op, method, workers, *times, avg, speedup, peak])
        print(size, op, method, workers, f"{avg:.4f} ms  x{speedup:.3f}", flush=True)

    expected_stock = stock(rows)
    expected_prices = reprice(rows)
    stats = statistics(rows)
    record("stock", "Python", 1, lambda: stock(rows), expected_stock)
    record("reprice", "Python", 1, lambda: reprice(rows), expected_prices)
    record("statistics", "Python", 1, lambda: statistics(rows), stats)
    record("search", "Python", 1, lambda: search(rows), search(rows))
    record("sort", "Python", 1, lambda: sort_price(rows), sort_price(rows))
    prices, units = columns(rows)
    record("stock", "NumPy", 1, lambda: value(prices, units), expected_stock)
    record("reprice", "NumPy", 1, lambda: changed(prices), expected_prices)
    record("stock", "NumPy+input", 1, lambda: value(*columns(rows)), expected_stock)
    record(
        "reprice",
        "NumPy+input",
        1,
        lambda: changed(np.fromiter((p.price for p in rows), np.int64, size)),
        expected_prices,
    )

    report = Report(rows)

    def cold() -> dict[str, tuple[int, int]]:
        report.read.cache_clear()
        return dict(report.read())

    record("statistics", "cold", 1, cold, stats)

    def hot() -> dict[str, tuple[int, int]]:
        return dict(report.read())

    assert hot() == stats
    times = [s * 1000 / 10000 for s in repeat(hot, number=10000, repeat=5)]
    avg = sum(times) / len(times)
    peak = measure(hot, stats)[2]
    results.append([size, "statistics", "warm", 1, *times, avg, base["statistics"] / avg, peak])
    print(report.read.cache_info(), flush=True)
    for name, maker in [("Threads", threaded), ("Processes", processes)]:
        for n in (1, 2, 4, 8):
            with maker(n) as pool:
                record("stock", name, n, lambda: parallel(pool, rows, n, "stock"), expected_stock)
                record(
                    "reprice", name, n, lambda: parallel(pool, rows, n, "reprice"), expected_prices
                )
    return results


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("Без Lock:", race(False), "З Lock:", race(True))
    with (OUT / "benchmark.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "size",
                "operation",
                "method",
                "workers",
                *[f"run{i}_ms" for i in range(1, 6)],
                "mean_ms",
                "speedup",
                "peak_bytes",
            ]
        )
        for size in (10000, 100000, 300000):
            writer.writerows(run(size))
            file.flush()


if __name__ == "__main__":
    main()
