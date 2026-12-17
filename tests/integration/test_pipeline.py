import json

import pytest

from reliable_importer.exporters import atomic_output
from reliable_importer.main import run
from reliable_importer import exporters

pytestmark = pytest.mark.integration


@pytest.fixture
def csv_path(tmp_path):
    source = tmp_path / "data/products.csv"
    source.parent.mkdir()
    source.write_text(
        "product_id,name,category,price,quantity\n"
        "1,Миша,Техніка,450.50,3\n"
        "2,Кабель,Аксесуари,95,2\n"
        "3,Брак,Техніка,-1,4\n",
        encoding="utf-8",
    )
    return source


def test_pipeline(tmp_path, csv_path, config_path):
    target = tmp_path / "output/products.json"
    assert not target.exists()
    assert run(config_path) == 0
    records = json.loads(target.read_text(encoding="utf-8"))
    assert records == [
        {"product_id": 1, "name": "Миша", "category": "Техніка", "price": "450.50", "quantity": 3}
    ]
    log = (tmp_path / "logs/import.log").read_text(encoding="utf-8")
    assert "малий запас, ID 2" in log and "Рядок 4:" in log


def test_threshold_zero(tmp_path, csv_path, config_path, monkeypatch):
    monkeypatch.setenv("STORE_MIN_STOCK", "0")
    assert run(config_path) == 0
    data = json.loads((tmp_path / "output/products.json").read_bytes())
    assert [p["product_id"] for p in data] == [1, 2]


def test_atomic_failure(tmp_path, config_path, csv_path, monkeypatch):
    target = tmp_path / "output/products.json"
    target.parent.mkdir()
    target.write_bytes(b'[{"old":true}]')

    def broken(item):
        raise OSError("Збій запису")

    monkeypatch.setattr(exporters, "serialize", broken)
    assert run(config_path) == 1
    assert target.read_bytes() == b'[{"old":true}]'
    assert not list(target.parent.glob("*.tmp"))


def test_context_cleanup(tmp_path):
    target = tmp_path / "items.json"
    with pytest.raises(RuntimeError):
        with atomic_output(target) as file:
            file.write("[")
            raise RuntimeError("Перервано")
    assert file.closed
    assert not list(tmp_path.iterdir())


def test_bad_header(config_path, csv_path, tmp_path):
    csv_path.write_text("abc,def", encoding="utf-8")
    assert run(config_path) == 1
    assert not (tmp_path / "output/products.json").exists()


def test_parent_is_file(tmp_path, csv_path, config_path):
    obstacle = tmp_path / "output"
    obstacle.write_text("залишити", encoding="utf-8")
    assert run(config_path) == 1
    assert obstacle.read_text(encoding="utf-8") == "залишити"
