import sqlite3
import sys
from contextlib import closing
from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, text
from sqlalchemy.exc import IntegrityError

from domain_app.models import InsufficientStock
from store_db.database import engine_for, sessions
from store_db.main import main, seed
from store_db.models import Base
from store_db.queries import find_products
from store_db.repositories import CategoryRepository, ProductRepository
from store_db.services import purchase_product

pytestmark = pytest.mark.integration


@pytest.fixture
def factory(tmp_path):
    engine = engine_for(tmp_path / "test.sqlite3")
    Base.metadata.create_all(engine)
    try:
        yield sessions(engine)
    finally:
        engine.dispose()


@pytest.fixture
def catalog(factory):
    with factory.begin() as session:
        seed(session)
    return factory


def test_crud(factory):
    with factory.begin() as s:
        groups = CategoryRepository(s)
        group = groups.add("Спорт")
        groups.rename(group.id, "Фітнес")
        p = ProductRepository(s).add("М'яч", group.id, Decimal("90"), 5, "Синій")
    with factory.begin() as s:
        repo = ProductRepository(s)
        item = repo.get(p.id)
        assert item.category.name == "Фітнес"
        assert item.description == "Синій"
        repo.update(p.id, Decimal("125.35"), 3)
    with factory.begin() as s:
        repo = ProductRepository(s)
        item = repo.get(p.id)
        assert (item.price, item.quantity) == (12535, 3)
        repo.delete(p.id)
        CategoryRepository(s).delete(group.id)
    with factory() as s:
        with pytest.raises(LookupError):
            ProductRepository(s).get(p.id)
        with pytest.raises(LookupError):
            CategoryRepository(s).get(group.id)


def test_filter(catalog, tmp_path):
    with catalog() as s:
        items = ProductRepository(s).search(category="аУдІо")
        assert [p.name for p in items] == ["Навушники", "Колонки"]
        assert ProductRepository(s).search("МИШ")[0].id == 1
    db = tmp_path / "test.sqlite3"
    assert [r["id"] for r in find_products(db, category="Аудіо")] == [4, 5]
    assert [r["id"] for r in find_products(db, "МИШ", "техніка")] == [1]
    assert not find_products(db, "Миша", "Аудіо")
    assert not find_products(db, "'%")


def test_empty(factory):
    with factory() as s:
        repo = ProductRepository(s)
        assert repo.stock_value() == 0
        assert repo.most_expensive() is None


def test_stock_value(catalog):
    with catalog() as s:
        assert ProductRepository(s).stock_value() == Decimal("5912.00")


def test_most_expensive(catalog):
    with catalog() as s:
        assert ProductRepository(s).most_expensive().name == "Клавіатура"


def test_purchase(catalog):
    assert purchase_product(catalog, 1, 2) == 2
    with catalog() as s:
        repo = ProductRepository(s)
        assert repo.get(1).quantity == 2
        assert repo.stock_value() == Decimal("5011.00")


def test_shortage(catalog):
    with pytest.raises(InsufficientStock):
        purchase_product(catalog, 1, 5)
    with catalog() as s:
        assert ProductRepository(s).get(1).quantity == 4


def test_rollback_after_update(catalog):
    def fail(session):
        assert ProductRepository(session).get(1).quantity == 2
        raise RuntimeError("Збій перед commit")

    event.listen(catalog, "before_commit", fail)
    with pytest.raises(RuntimeError, match="Збій"):
        purchase_product(catalog, 1, 2)
    with catalog() as s:
        assert ProductRepository(s).get(1).quantity == 4


def test_invalid_purchase(catalog):
    with pytest.raises(LookupError):
        purchase_product(catalog, 100, 2)
    for code, qty in [(0, 1), (1, 0), (1, -1)]:
        with pytest.raises(ValueError):
            purchase_product(catalog, code, qty)


def test_constraints(catalog):
    for sql in [
        "DELETE FROM categories WHERE id=1",
        "UPDATE products SET category_id=999 WHERE id=1",
        "UPDATE products SET quantity=-1 WHERE id=1",
        "UPDATE products SET price=-1 WHERE id=1",
        "INSERT INTO categories(name) VALUES ('Аудіо')",
    ]:
        with pytest.raises(IntegrityError), catalog.begin() as s:
            s.execute(text(sql))


def test_migration(tmp_path):
    path = tmp_path / "migration.sqlite3"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", "sqlite:///" + path.as_posix())
    command.upgrade(cfg, "001")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO categories(name) VALUES ('Аудіо')")
        db.execute(
            "INSERT INTO products(name,category_id,price,quantity) VALUES ('Радіо',1,18000,3)"
        )
    command.upgrade(cfg, "head")
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT name, description FROM products").fetchone() == ("Радіо", None)
    command.downgrade(cfg, "001")
    with closing(sqlite3.connect(path)) as db:
        assert "description" not in [r[1] for r in db.execute("PRAGMA table_info(products)")]
        assert db.execute("SELECT quantity FROM products").fetchone() == (3,)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE products SET quantity=-1")
    command.upgrade(cfg, "head")


def test_cli(factory, tmp_path, monkeypatch, capsys):
    def run(args, status=0):
        monkeypatch.setattr(
            sys, "argv", ["store-db", "--db", str(tmp_path / "test.sqlite3"), *args.split()]
        )
        assert main() == status
        return capsys.readouterr().out

    run("seed")
    run("seed", 1)
    assert "5912.00" in run("list")
    run("demo")
    run("category Спорт")
    run("category Спорт", 1)
    run("add Ролики 4 970 4 --description Сині")
    assert "Сині" in run("get 7")
    run("update 7 930 5")
    assert "930.00" in run("find --category Спорт")
    run("buy 7 5")
    run("buy 7 1", 1)
    run("delete 7")
    run("get 7", 1)
