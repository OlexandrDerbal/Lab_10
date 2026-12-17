import csv

from .cache import Report
from .catalog import Item, generate
from .parallel import race
from .profile import OUT


def main() -> None:
    print("Два списання по 1 шт. із 10. Очікується 8.")
    print("Без Lock:", race(False), "З Lock:", race(True))
    rows = generate(100_000)
    cache = Report(rows)
    print("Техніка (шт., коп.):", dict(cache.read())["Техніка"])
    cache.read()
    print(cache.read.cache_info())
    cache.replace(rows + (Item("Миша", "Техніка", 45050, 4),))
    print("Після додавання:", dict(cache.read())["Техніка"])
    print(cache.read.cache_info())
    print("Перерахунок цін для 300 000 товарів")
    print("Метод           Виконавці   Час, мс   Прискорення")
    with (OUT / "benchmark.csv").open(encoding="utf8") as file:
        for row in csv.DictReader(file):
            if row["size"] == "300000" and row["operation"] == "reprice":
                print(
                    f"{row['method']:16}{row['workers']:>5}"
                    f"{float(row['mean_ms']):14.3f}{float(row['speedup']):12.3f}"
                )


if __name__ == "__main__":
    main()
