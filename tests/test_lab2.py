import pytest
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from online_store import processors as ops
from online_store.analytics import subtotals
from online_store.data import sample_products
from online_store.main import main
from online_store.services import stock_value


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.items = sample_products()

    def test_groups(self) -> None:
        self.assertEqual(ops.categories(self.items), {"техніка", "аудіо", "аксесуари"})
        for key, group in ops.group_items(self.items).items():
            self.assertEqual(len(group), ops.counts(self.items)[key])
            self.assertEqual(len(group), 2)

    def test_totals(self) -> None:
        out = StringIO()
        with redirect_stdout(out):
            result = subtotals(items=self.items)
        self.assertEqual(result, {"техніка": 3002, "аудіо": 1700, "аксесуари": 1210})
        self.assertEqual(sum(result.values()), stock_value(self.items))
        self.assertEqual(subtotals.__name__, "subtotals")
        self.assertIn("мкс", out.getvalue())

    def test_boundary(self) -> None:
        low = ops.select(self.items, ops.below(3))
        self.assertEqual([p.quantity for p in low], [1, 2, 0])
        self.assertEqual(ops.select(self.items, ops.below(0)), [])

    def test_combined(self) -> None:
        rule = ops.matches(category=" ТЕХНІКА ")
        result = ops.select(self.items, rule, ops.below(3))
        self.assertEqual(result, [self.items[1]])
        with self.assertRaises(ValueError):
            ops.matches(unknown="x")

    def test_sort(self) -> None:
        result = ops.ordered(self.items, lambda p: p.price, reverse=True)
        self.assertEqual(result[0].name, "Клавіатура")
        self.assertEqual(self.items[0].name, "Миша")

    def test_index(self) -> None:
        index = ops.make_index(self.items)
        for code in range(9):
            self.assertIs(index.get(code), ops.linear(self.items, code))
        self.assertIs(index[6], self.items[-1])
        self.assertIsNone(index.get(7))

    def test_empty(self) -> None:
        self.assertEqual(ops.group_items([]), {})
        self.assertEqual(ops.categories([]), set())
        self.assertEqual(ops.make_index([]), {})

    @pytest.mark.integration
    def test_menu(self) -> None:
        commands = ["1", "Миша", "USB", "10,50", "2", "8", "7", "0"]
        out = StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(out):
            main()
        self.assertIn("Миша | USB | 10.50 грн | 2 шт.", out.getvalue())
