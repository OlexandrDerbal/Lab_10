"""Демонстрація варіанта 3 на даних попередньої лабораторної."""

from online_store.data import SAMPLE

from .catalog import StoreCatalog
from .dto import from_data
from .models import Cart, Customer, InsufficientStock, InventoryItem
from .pricing import NoDiscount, PercentageDiscount
from .protocols import Repository
from .repositories import InMemoryRepository
from .services import CheckoutService, ConsoleNotifier


def make_catalog() -> StoreCatalog:
    repo = InMemoryRepository[InventoryItem]()
    assert isinstance(repo, Repository)
    catalog = StoreCatalog(repo)
    for code, (name, category, price, qty) in enumerate(SAMPLE, 1):
        catalog.add(
            from_data(
                {"id": code, "name": name, "category": category, "price": price, "quantity": qty}
            )
        )
    return catalog


def main() -> None:
    catalog = make_catalog()
    for p in catalog.search():
        print(
            f"{p.id} {p.name:12} {p.category.name:10} "
            f"{str(p.price):>12}   {catalog.get(p.id).quantity} шт."
        )
    print("Вартість запасів:", catalog.value)
    print("Пошук «МИШ»:", [p.name for p in catalog.search("МИШ")])
    print("Техніка:", [p.name for p in catalog.search(category="Техніка")])
    best = catalog.most_expensive()
    if best:
        print("Найдорожчий товар:", best.name, best.price)
    cart = Cart(Customer(1, "Олександр"))
    cart.add(catalog.get(1).product, 2)
    cart.add(catalog.get(2).product, 1)
    print("Позицій:", len(cart), "| Без знижки:", NoDiscount().apply(cart.total))
    policy = PercentageDiscount(10)
    service = CheckoutService(catalog, policy, ConsoleNotifier())
    print(policy.label)
    service.checkout(cart)
    print("Залишок мишей:", catalog.get(1).quantity)
    print("Залишок клавіатур:", catalog.get(2).quantity)
    print("Вартість запасів після продажу:", catalog.value)
    cart.add(catalog.get(2).product, 1)
    try:
        service.checkout(cart)
    except InsufficientStock as error:
        print("Відмова:", error)
    catalog.restock(2, 3)
    print("Після поповнення:", catalog.get(2).quantity, "шт.")
    print("Вартість запасів після поповнення:", catalog.value)


if __name__ == "__main__":
    main()
