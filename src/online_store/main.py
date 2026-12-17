"""Консольне меню інтернет-магазину."""

import re
from decimal import Decimal

from . import processors as ops
from .data import sample_products
from .display import summary
from . import services
from .models import Product

MENU = (
    "1 Додати   2 Список   3 Вартість залишків   4 Пошук\n"
    "5 Категорія   6 Найдорожчий товар   7 Аналіз\n"
    "8 За кодом   9 Категорія і залишок   0 Вихід"
)


def read_text(prompt: str) -> str:
    value = input(prompt).strip()
    if not value:
        raise ValueError("Поле не може бути порожнім.")
    return value


def read_product() -> Product:
    name = read_text("Назва: ")
    category = read_text("Категорія: ")
    price = read_text("Ціна, грн: ").replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,12}([.][0-9]{1,2})?", price):
        raise ValueError("Укажіть ціну від 0 до 999999999999,99 грн.")
    quantity = read_text("Кількість: ")
    if not re.fullmatch(r"[0-9]{1,10}", quantity):
        raise ValueError("Потрібне ціле число від 0 до 9999999999.")
    return Product(name, category, Decimal(price), int(quantity))


def show(products: list[Product]) -> None:
    if not products:
        print("Товарів не знайдено.")
    for p in products:
        print(f"{p.name} | {p.category} | {p.price:.2f} грн | {p.quantity} шт.")


def number(prompt: str) -> int:
    value = read_text(prompt)
    if not re.fullmatch(r"[0-9]{1,10}", value):
        raise ValueError("Введіть невід’ємне ціле число до 10 цифр.")
    return int(value)


def main() -> None:
    products = sample_products()
    index = ops.make_index(products)
    print("Інтернет-магазин")
    print(MENU)
    while True:
        try:
            command = input("Дія (m — меню): ").strip()
            if command == "0":
                break
            elif command == "1":
                services.add_product(products, read_product())
                index[len(products)] = products[-1]
                print("Код нового товару:", len(products))
            elif command == "2":
                for code, product in index.items():
                    print(f"{code}. ", end="")
                    show([product])
            elif command == "3":
                total = services.stock_value(products)
                print(f"Вартість залишків: {total:.2f} грн")
            elif command == "4":
                query = read_text("Частина назви: ")
                show(services.search(products, query))
            elif command == "5":
                category = read_text("Категорія: ")
                show(services.by_category(products, category))
            elif command == "6":
                item = services.most_expensive(products)
                show([item] if item else [])
            elif command == "7":
                summary(products, number("Поріг кількості: "))
            elif command == "8":
                item = index.get(number("Код: "))
                show([item] if item else [])
            elif command == "9":
                key = read_text("Категорія: ")
                limit = number("Поріг кількості: ")
                show(ops.select(products, ops.matches(category=key), ops.below(limit)))
            elif command == "m":
                print(MENU)
            else:
                print("Невідома команда.")
        except ValueError as error:
            print(f"Помилка: {error}")
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    main()
