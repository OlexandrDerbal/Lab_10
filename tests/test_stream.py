import pytest
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from stream_processor.analytics import aggregate
from stream_processor.batches import Batches, batches
from stream_processor.dataset import HEADER, generate
from stream_processor.experiment import run
from stream_processor.filters import find, select
from stream_processor.parsers import Stats
from stream_processor.pipeline import stream


class StreamTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.csv"
        generate(self.path, 6)
        self.stats = Stats()

    def test_batches(self) -> None:
        source = Batches(range(5), 2)
        self.assertIs(iter(source), source)
        self.assertEqual(next(source), (0, 1))
        self.assertEqual(list(source), [(2, 3), (4,)])
        with self.assertRaises(StopIteration):
            next(source)
        with self.assertRaises(ValueError):
            list(batches([], 0))

    def test_validation(self) -> None:
        rows = [
            ",".join(HEADER),
            '1,"Кабель, USB", Техніка ,10.50,2',
            "2,B,C,-1,2",
            "3,A,B,1,-3",
            "4,A,B,1,2.5",
            "5,A,B,NaN,1",
            "6,A,B,1.023,2",
            "7,A",
            "8,,B,1,1",
        ]
        self.path.write_text("\n".join(rows), encoding="utf-8")
        with stream([self.path], self.stats) as items:
            valid = list(items)
        self.assertEqual(self.stats, Stats(8, 4, 3))
        self.assertEqual(len(valid), 1)
        self.assertEqual(valid[0].name, "Кабель, USB")
        self.assertEqual(valid[0].category, "Техніка")

    def test_header(self) -> None:
        self.path.write_text("abc", encoding="utf-8")
        with self.assertRaises(ValueError), stream([self.path], self.stats) as s:
            next(s)

    def test_empty(self) -> None:
        generate(self.path, 0)
        with stream([self.path], self.stats) as items:
            report = aggregate(items)
        self.assertIsNone(report.best)
        self.assertEqual(report.value, 0)

    def test_totals(self) -> None:
        with stream([self.path], self.stats) as items:
            report = aggregate(items, 4)
        self.assertEqual(report.value, Decimal("5912"))
        self.assertEqual(report.groups["техніка"].units, 5)
        self.assertEqual(report.parts, 2)
        self.assertEqual(report.best.product_id, 2)

    def test_lazy_search(self) -> None:
        with stream([self.path], self.stats) as items:
            self.assertEqual(self.stats.total, 0)
            self.assertEqual(find(items, code=2).product_id, 2)
            self.assertEqual(self.stats.total, 2)
            self.assertEqual(find(items, name="НАВУШ").product_id, 4)
            self.assertIsNone(find(items, code=99))

    def test_strict_limit(self) -> None:
        with stream([self.path], self.stats) as items:
            self.assertEqual(list(select(items, "аксесуари", 3)), [])
        with stream([self.path], self.stats) as items:
            self.assertEqual(next(select(items, "Аудіо", 1)).quantity, 0)

    def test_multiple_files(self) -> None:
        with stream([self.path, self.path], self.stats) as items:
            self.assertEqual(aggregate(items).value, 11824)

    def test_equivalent(self) -> None:
        generate(self.path, 1000)
        eager = run(self.path, True)
        lazy = run(self.path, False)
        self.assertEqual(eager[:2], lazy[:2])
        self.assertEqual(lazy[1], Stats(1000, 0, 2))


pytestmark = pytest.mark.integration
