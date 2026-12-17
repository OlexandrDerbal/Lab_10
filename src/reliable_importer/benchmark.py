"""Порівняння способів читання одного й того самого CSV."""

import gc
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .dataset import generate
from .readers import read_rows


def consume(path: Path, eager: bool) -> tuple[int, int]:
    source = read_rows(path)
    rows = list(source) if eager else source
    count = units = 0
    for _, row in rows:
        count += 1
        units += int(row["quantity"])
    return count, units


def main(sizes: tuple[int, ...] = (10_000, 100_000, 500_000)) -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sample.csv"
        print("Записи  Спосіб       Час, с     Пік, МіБ     Одиниці")
        for n in sizes:
            generate(path, n)
            baseline = consume(path, False)
            for eager in (True, False):
                gc.collect()
                start = perf_counter()
                result = consume(path, eager)
                elapsed = perf_counter() - start
                gc.collect()
                tracemalloc.start()
                try:
                    measured = consume(path, eager)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                assert result == baseline == measured and result[0] == n
                mode = "список" if eager else "потік"
                print(
                    f"{n:6}  {mode:7} {elapsed:11.5f} {peak / 2**20:12.3f} {result[1]:11}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
