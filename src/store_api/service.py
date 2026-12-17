from decimal import Decimal

from sqlalchemy.orm import Session, sessionmaker

from store_db.models import Product
from store_db.repositories import CategoryRepository, ProductRepository
from store_db.services import purchase_product

from .schemas import ProductCreate, ProductOut, ProductPatch, Receipt, Summary


def view(p: Product) -> ProductOut:
    return ProductOut(
        id=p.id,
        name=p.name,
        category_id=p.category_id,
        price=p.uah.quantize(Decimal("0.01")),
        quantity=p.quantity,
        description=p.description,
    )


class Catalog:
    def __init__(self, factory: sessionmaker[Session]):
        self.factory = factory

    def search(self, name: str, category: str, offset: int, limit: int) -> list[ProductOut]:
        with self.factory() as s:
            items = ProductRepository(s).search(name, category)
            return [view(p) for p in items[offset : offset + limit]]

    def by_category(self, code: int) -> list[ProductOut]:
        with self.factory() as s:
            group = CategoryRepository(s).get(code)
            return [view(p) for p in sorted(group.products, key=lambda p: p.id)]

    def get(self, code: int) -> ProductOut:
        with self.factory() as s:
            return view(ProductRepository(s).get(code))

    def create(self, data: ProductCreate) -> ProductOut:
        with self.factory.begin() as s:
            CategoryRepository(s).get(data.category_id)
            return view(ProductRepository(s).add(**data.model_dump()))

    def patch(self, code: int, data: ProductPatch) -> ProductOut:
        with self.factory.begin() as s:
            repo = ProductRepository(s)
            old = repo.get(code)
            price = old.uah if data.price is None else data.price
            qty = old.quantity if data.quantity is None else data.quantity
            return view(repo.update(code, price, qty))

    def delete(self, code: int) -> None:
        with self.factory.begin() as s:
            ProductRepository(s).delete(code)

    def buy(self, code: int, units: int) -> Receipt:
        left = purchase_product(self.factory, code, units)
        return Receipt(id=code, remaining=left)

    def summary(self) -> Summary:
        with self.factory() as s:
            repo = ProductRepository(s)
            best = repo.most_expensive()
            total = repo.stock_value().quantize(Decimal("0.01"))
            return Summary(stock_value=total, most_expensive=view(best) if best else None)

    def preview(self) -> list[dict[str, int]]:
        """Прогноз цін у копійках без запису змін у базу."""
        import numpy as np
        from store_perf.vector import changed

        with self.factory() as s:
            items = ProductRepository(s).search()
            prices = np.fromiter((p.price for p in items), np.int64, len(items))
            return [
                {"id": item.id, "price_cents": price}
                for item, price in zip(items, changed(prices), strict=True)
            ]
