import pytest
import unittest
from decimal import Decimal

from domain_app.catalog import StoreCatalog
from domain_app.design import CsvProcessor, Processor, Recorder, parse_csv, validate
from domain_app.main import make_catalog
from domain_app.models import Cart, Customer, InsufficientStock, StockError
from domain_app.pricing import NoDiscount, PercentageDiscount
from domain_app.repositories import InMemoryRepository
from domain_app.services import CheckoutService
from domain_app.value_objects import Money, ZERO


class DomainTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = make_catalog()
        self.cart = Cart(Customer(1, "Олександр"))
        self.mouse = self.catalog.get(1)
        self.keyboard = self.catalog.get(2)
        self.out = Recorder()
        self.service = CheckoutService(self.catalog, PercentageDiscount(10), self.out)

    def test_catalog(self) -> None:
        self.assertEqual(self.catalog.value, Money(Decimal(5912)))
        self.assertEqual(self.catalog.most_expensive(), self.keyboard.product)
        self.assertEqual(self.catalog.search("миш", "ТЕХНІКА"), [self.mouse.product])
        self.assertEqual(len(self.catalog.search(category="аудіо")), 2)
        self.assertEqual(self.catalog.search("сканер"), [])

    def test_empty(self) -> None:
        empty = StoreCatalog(InMemoryRepository())
        self.assertEqual(empty.value, ZERO)
        self.assertIsNone(empty.most_expensive())
        with self.assertRaises(ValueError):
            self.service.checkout(self.cart)

    def test_duplicate(self) -> None:
        with self.assertRaises(ValueError):
            self.catalog.add(self.mouse)
        with self.assertRaises(KeyError):
            self.catalog.get(999)

    def test_quantity(self) -> None:
        with self.assertRaises(StockError):
            self.mouse.quantity = -1
        self.assertEqual(self.mouse.quantity, 4)
        self.catalog.restock(1, 2)
        self.assertEqual(self.mouse.quantity, 6)

    def test_lines(self) -> None:
        for _ in range(2):
            self.cart.add(self.mouse.product, 1)
        self.assertIn(1, self.cart)
        self.assertEqual(len(self.cart), 1)
        self.assertEqual(self.cart[1].units, 2)
        self.assertEqual(self.cart.total, Money(Decimal(901)))
        self.assertEqual(len(Cart(self.cart.customer)), 0)
        with self.assertRaises(ValueError):
            self.cart.add(self.mouse.product, 0)

    def test_sale(self) -> None:
        self.cart.add(self.mouse.product, 2)
        self.cart.add(self.keyboard.product, 1)
        self.assertEqual(self.service.checkout(self.cart), Money(Decimal("1890.90")))
        self.assertEqual(self.catalog.value, Money(Decimal(3811)))
        self.assertEqual(len(self.out.messages), 1)
        self.assertFalse(self.cart)

    def test_failure_preserves_stock(self) -> None:
        self.cart.add(self.mouse.product, 1)
        self.cart.add(self.keyboard.product, 2)
        with self.assertRaises(InsufficientStock):
            self.service.checkout(self.cart)
        self.assertEqual((self.mouse.quantity, self.keyboard.quantity), (4, 1))
        self.assertEqual(len(self.cart), 2)
        self.assertEqual(self.out.messages, [])

    def test_money(self) -> None:
        for value in ("-1", "0.001", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                Money(Decimal(value))
        price = Money(Decimal("0.05"))
        self.assertEqual(PercentageDiscount(50).apply(price), Money(Decimal("0.03")))
        self.assertEqual(NoDiscount().apply(price), price)
        self.assertEqual(PercentageDiscount(100).apply(price), ZERO)
        with self.assertRaises(ValueError):
            PercentageDiscount(101)

    def test_design(self) -> None:
        custom = Processor(parse_csv, validate, lambda x: str(x[1]))
        self.assertEqual(custom.process("Миша,4"), "4")
        for processor in (custom, CsvProcessor()):
            with self.assertRaises(ValueError):
                processor.process("Миша,-1")


pytestmark = pytest.mark.integration
