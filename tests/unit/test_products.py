from decimal import Decimal

import pytest

from domain_app.catalog import StoreCatalog
from domain_app.models import StockError
from domain_app.pricing import PercentageDiscount
from domain_app.repositories import InMemoryRepository
from domain_app.value_objects import Money, ZERO


def test_product_created(item):
    assert item.product.id == 1
    assert item.product.name == "Миша"
    assert item.product.category.name == "Техніка"
    assert item.product.price.amount == Decimal("450.50")


@pytest.mark.parametrize(
    "price", ["-0.01", "0.001", "NaN", "Infinity"], ids=["negative", "fraction", "nan", "infinite"]
)
def test_bad_price(make_item, price):
    with pytest.raises(ValueError):
        make_item(price=price)


@pytest.mark.parametrize("qty", [-1, 1.5, True, "3"])
def test_bad_quantity_keeps_old_value(item, qty):
    with pytest.raises(StockError, match="цілою"):
        item.quantity = qty
    assert item.quantity == 4


@pytest.mark.parametrize("fields", [{"code": 0}, {"name": " "}, {"category": ""}])
def test_bad_identity(make_item, fields):
    with pytest.raises(ValueError):
        make_item(**fields)


def test_zero_price_and_stock(make_item):
    assert make_item(price="0", qty=0).value == ZERO


@pytest.mark.parametrize("percent, expected", [(0, 100), (10, 90), (100, 0)])
def test_discount(percent, expected):
    result = PercentageDiscount(percent).apply(Money(Decimal("100")))
    assert result.amount == pytest.approx(Decimal(expected))


@pytest.mark.parametrize("percent", [-1, 101, True])
def test_invalid_discount(percent):
    with pytest.raises(ValueError):
        PercentageDiscount(percent)


def test_empty_catalog():
    store = StoreCatalog(InMemoryRepository())
    assert store.search() == []
    assert store.value == ZERO
    assert store.most_expensive() is None


def test_add_and_find(catalog, make_item):
    added = make_item(2, "Кабель", "95", 8, "Аксесуари")
    catalog.add(added)
    assert catalog.get(2) is added
    assert catalog.search(" КАБ ") == [added.product]
    assert catalog.search("телефон") == []


def test_category_is_case_insensitive(catalog, make_item, item):
    catalog.add(make_item(2, "Кабель", category="Аксесуари"))
    assert catalog.search(category=" ТЕХНІКА ") == [item.product]


def test_total_and_maximum_use_different_rules(catalog, make_item):
    expensive = make_item(2, "Клавіатура", "1200", 1)
    catalog.add(expensive)
    assert catalog.value.amount == Decimal("3002.00")
    assert catalog.most_expensive() == expensive.product


def test_bad_restock(catalog, item):
    with pytest.raises(ValueError):
        catalog.restock(1, 0)
    assert item.quantity == 4


def test_boolean_cannot_restock_product_one(catalog, item):
    with pytest.raises(ValueError):
        catalog.restock(True, 2)
    assert item.quantity == 4
