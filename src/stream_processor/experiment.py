"""Порівняння однакових обчислень із різним способом читання."""

import gc
import tracemalloc
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .analytics import Report, aggregate
from .dataset import generate
from .filters import select
from .parsers import Stats
from .pipeline import stream

SIZES = (10_000, 100_000, 500_000)


def run(path: Path, eager: bool) -> tuple[Report, Stats, float, float]:
    stats = Stats()
    start = perf_counter()
    with stream([path], stats) as source:
        items = iter(list(source)) if eager else source
        first = next(items, None)
        delay = perf_counter() - start
        prefix = () if first is None else (first,)
        report = aggregate(chain(prefix, items))
    return report, stats, perf_counter() - start, delay


def early(path: Path, eager: bool) -> None:
    stats = Stats()
    start = perf_counter()
    with stream([path], stats) as source:
        matches = select(source, "Техніка", 3)
        if eager:
            found = list(matches)
            first = found[0] if found else None
        else:
            first = next(matches, None)
    elapsed = perf_counter() - start
    assert first and first.product_id == 2
    print(f"{'eager' if eager else 'lazy':6} {stats.total:9} {first.product_id:5} {elapsed:13.7f}")


def main() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "items.csv"
        print("Записи  Режим   Усього, с   Пік, МіБ   Перший, мс")
        for n in SIZES:
            generate(path, n)
            baseline = None
            for eager in (True, False):
                gc.collect()
                report, stats, total, delay = run(path, eager)
                assert stats.total == n
                assert report.positions == n - stats.invalid - stats.malformed
                if eager:
                    baseline = (report, stats)
                else:
                    assert (report, stats) == baseline
                gc.collect()
                tracemalloc.start()
                try:
                    measured = run(path, eager)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                assert measured[:2] == baseline
                mode = "eager" if eager else "lazy"
                print(
                    f"{n:6}  {mode:5} {total:11.5f} {peak / 2**20:10.3f} {delay * 1000:13.4f}",
                    flush=True,
                )
        generate(path, 1_000_000)
        print("Режим  Прочитано    ID        Час, с")
        early(path, True)
        early(path, False)


if __name__ == "__main__":
    main()
