"""Консольний клієнт бази інтернет-магазину."""

import argparse
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from online_store.data import SAMPLE

from .database import DB, engine_for, sessions
from .models import Product
from .queries import find_products
from .repositories import CategoryRepository, ProductRepository
from .services import purchase_product


def seed(session: Session) -> None:
    groups = CategoryRepository(session)
    products = ProductRepository(session)
    if products.search():
        raise ValueError("Каталог уже містить товари")
    ids: dict[str, int] = {}
    for name, category, price, qty in SAMPLE:
        if category not in ids:
            ids[category] = groups.add(category).id
        products.add(name, ids[category], Decimal(price), qty, f"{category}: {name}")


def show(p: Product) -> None:
    print(f"{p.id} | {p.name:12} | {p.category.name:10} | {p.uah:7.2f} грн | {p.quantity} шт.")


def parser() -> argparse.ArgumentParser:
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("--db", type=Path, default=DB)
    sub = app.add_subparsers(dest="action", required=True)
    for action in ("seed", "list", "demo"):
        sub.add_parser(action)
    find = sub.add_parser("find")
    find.add_argument("--name", default="")
    find.add_argument("--category", default="")
    group = sub.add_parser("category")
    group.add_argument("name")
    add = sub.add_parser("add")
    add.add_argument("name")
    add.add_argument("category_id", type=int)
    add.add_argument("price")
    add.add_argument("quantity", type=int)
    add.add_argument("--description")
    for action in ("update", "delete", "buy", "get"):
        cmd = sub.add_parser(action)
        cmd.add_argument("code", type=int)
        if action == "update":
            cmd.add_argument("price")
        if action in ("buy", "update"):
            cmd.add_argument("quantity", type=int)
    return app


def demo(factory: sessionmaker[Session]) -> None:
    # Усі зміни демонстрації CRUD скасовуємо перед виходом.
    with factory() as session:
        groups = CategoryRepository(session)
        repo = ProductRepository(session)
        category = groups.add("Демонстраційна категорія")
        p = repo.add("Чохол", category.id, Decimal("250"), 5)
        print("Створено товар із кодом", p.id)
        show(repo.get(p.id))
        show(repo.update(p.id, Decimal("275.50"), 8))
        repo.delete(p.id)
        groups.delete(category.id)
        print("Видалено товар і тимчасову категорію")
        session.rollback()


def execute(args: argparse.Namespace, factory: sessionmaker[Session]) -> None:
    action = args.action
    if action == "demo":
        demo(factory)
    elif action == "buy":
        left = purchase_product(factory, args.code, args.quantity)
        print(f"Покупку підтверджено. Залишок: {left} шт.")
    elif action == "find":
        rows = find_products(args.db, args.name, args.category)
        for row in rows:
            print(
                row["id"],
                row["name"],
                row["category"],
                f"{Decimal(row['price']) / 100:.2f} грн",
                row["quantity"],
                "шт.",
            )
        print("Знайдено:", len(rows))
    else:
        with factory.begin() as session:
            repo = ProductRepository(session)
            if action == "seed":
                seed(session)
                print("Додано початкові товари:", len(SAMPLE))
            elif action == "list":
                for p in repo.search():
                    show(p)
                print(f"Вартість запасів: {repo.stock_value():.2f} грн")
                best = repo.most_expensive()
                if best:
                    print("Найдорожчий товар:", best.name)
            elif action == "category":
                print("Код категорії:", CategoryRepository(session).add(args.name).id)
            elif action == "add":
                show(
                    repo.add(
                        args.name,
                        args.category_id,
                        Decimal(args.price),
                        args.quantity,
                        args.description,
                    )
                )
            elif action == "get":
                product = repo.get(args.code)
                show(product)
                print("Опис:", product.description or "—")
            elif action == "update":
                show(repo.update(args.code, Decimal(args.price), args.quantity))
            elif action == "delete":
                repo.delete(args.code)
                print("Видалено товар", args.code)


def main() -> int:
    args = parser().parse_args()
    if not args.db.is_file():
        print("Базу не знайдено. Виконайте alembic upgrade head")
        return 1
    engine = engine_for(args.db)
    try:
        execute(args, sessions(engine))
    except IntegrityError:
        print("Порушення обмежень. Перевірте назву та код категорії.")
        return 1
    except (ValueError, LookupError, InvalidOperation, OverflowError) as exc:
        print("Операцію скасовано:", exc)
        return 1
    except (SQLAlchemyError, sqlite3.Error) as exc:
        print("Перевірте базу та міграції:", type(exc).__name__)
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
