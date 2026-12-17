"""Консольний запуск обробки товарів."""

import argparse
import csv
from itertools import islice
from pathlib import Path

from .analytics import aggregate
from .dataset import INPUT
from .filters import find, select
from .parsers import Item, Stats
from .pipeline import stream


def show(p: Item) -> None:
    print(f"#{p.product_id} {p.name} | {p.category} | {p.price:.2f} грн | {p.quantity} шт.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, default=[INPUT])
    parser.add_argument("--category", default="", help="Категорія")
    parser.add_argument("--low", type=int, help="Кількість строго нижче порога")
    parser.add_argument("--batch", type=int, default=500, help="Розмір пакета")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--id", type=int, help="Точний ID")
    mode.add_argument("--name", help="Частина назви")
    mode.add_argument("--first", type=int, help="Перші N збігів")
    args = parser.parse_args()
    if args.batch <= 0 or (args.first is not None and args.first < 1):
        parser.error("Розмір пакета й кількість результатів мають бути додатними")
    if args.low is not None and args.low < 0:
        parser.error("Від’ємний поріг")
    if args.name is not None and not args.name.strip():
        parser.error("Порожня назва")
    stats = Stats()
    try:
        with stream(args.files, stats) as source:
            items = select(source, args.category, args.low)
            if args.id is not None or args.name is not None:
                match = find(items, args.id, args.name or "")
                if match:
                    show(match)
                else:
                    print("Збігів немає")
            elif args.first is not None:
                count = 0
                for item in islice(items, args.first):
                    show(item)
                    count += 1
                print("Виведено:", count)
            else:
                report = aggregate(items, args.batch)
                print(f"Позицій: {report.positions} | Пакетів: {report.parts}")
                for name, group in report.groups.items():
                    print(
                        f"{name}: {group.positions} поз. | {group.units} шт. "
                        f"| {group.value:.2f} грн"
                    )
                print(f"Вартість залишків: {report.value:.2f} грн")
                if report.best:
                    print("Найдорожчий товар:")
                    show(report.best)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(
        f"Прочитано: {stats.total} | Хибний формат: {stats.malformed} "
        f"| Хибні значення: {stats.invalid}"
    )


if __name__ == "__main__":
    main()
