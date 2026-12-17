import pytest
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory


from reliable_importer.config import load_config
from reliable_importer.dataset import HEADER, generate
from reliable_importer.exceptions import ConfigError, RecordValidationError
from reliable_importer.experiments import atomic, chaining
from reliable_importer.main import run
from reliable_importer.validators import integer


class ImportTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cfg = self.root / "config.yaml"
        self.source = self.root / "data/products.csv"
        self.target = self.root / "output/products.json"
        self.log = self.root / "logs/import.log"
        self.text = Path(__file__).with_name("default.yaml").read_text(encoding="utf-8")
        self.cfg.write_text(self.text, encoding="utf-8")
        generate(self.source, 1000, True)

    def execute(self, expected: int) -> str:
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(run(self.cfg), expected)
        return output.getvalue()

    def test_tolerant(self) -> None:
        result = self.execute(0)
        self.assertIn("коректних 1000, помилок 10", result)
        items = json.loads(self.target.read_text(encoding="utf-8"))
        self.assertEqual(len(items), 500)
        self.assertTrue(all(p["quantity"] >= 3 for p in items))
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("малий запас, ID 2", log)
        self.assertIn("Рядок 102: ID", log)

    def test_strict_preserves_previous(self) -> None:
        self.execute(0)
        old = self.target.read_bytes()
        self.cfg.write_text(self.text.replace("true", "false"), encoding="utf-8")
        self.assertIn("Усього 101,", self.execute(1))
        self.assertEqual(self.target.read_bytes(), old)
        self.assertFalse(list(self.target.parent.glob("*.tmp")))

    def test_bad_header_and_quotes(self) -> None:
        for text in ["bad,header", ",".join(HEADER) + '\n1,"oops']:
            self.source.write_text(text, encoding="utf-8")
            self.execute(1)
            self.assertFalse(self.target.exists())

    def test_file_missing(self) -> None:
        self.source.unlink()
        self.assertIn("Не знайдено", self.execute(1))

    def test_empty(self) -> None:
        generate(self.source, 0)
        self.execute(0)
        self.assertEqual(json.loads(self.target.read_text()), [])

    def test_invalid_settings(self) -> None:
        for settings in [
            "input: [",
            "[]",
            self.text.replace("true", '"false"'),
            self.text.replace("stock: 3", "stock: -2"),
            self.text.replace("version: 1", "version: 2"),
        ]:
            self.cfg.write_text(settings, encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(self.cfg)

    def test_causes(self) -> None:
        for fn in (chaining, lambda: integer("abc", "ID")):
            with self.assertRaises(RecordValidationError) as caught:
                fn()
            self.assertIsInstance(caught.exception.__cause__, ValueError)

    def test_export_failure(self) -> None:
        with redirect_stdout(io.StringIO()):
            atomic(self.root, self.cfg)

    def test_zero_and_extra_field(self) -> None:
        self.source.write_text(
            ",".join(HEADER) + '\n1,"Миша, USB",Техніка,0,0\n2,B,Аудіо,2,5,X', encoding="utf-8"
        )
        self.cfg.write_text(self.text.replace("stock: 3", "stock: 0"), encoding="utf-8")
        self.assertIn("коректних 1, помилок 1", self.execute(0))
        self.assertIn("Миша, USB", self.target.read_text(encoding="utf-8"))


pytestmark = pytest.mark.integration
