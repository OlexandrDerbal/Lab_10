from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from .models import Category, Product


def cents(price: Decimal) -> int:
    if not price.is_finite() or price < 0 or price > Decimal("999999999.99"):
        raise ValueError("Ціна поза межами діапазону")
    scaled = price * 100
    if scaled != int(scaled):
        raise ValueError("Ціну задають із точністю до копійки")
    return int(scaled)


def text(value: str) -> str:
    if not value.strip():
        raise ValueError("Порожня назва")
    return value.strip()


class CategoryRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, name: str) -> Category:
        category = Category(name=text(name))
        self.session.add(category)
        self.session.flush()
        return category

    def get(self, code: int) -> Category:
        obj = self.session.get(Category, code)
        if obj is None:
            raise LookupError("Категорію не знайдено")
        return obj

    def rename(self, code: int, name: str) -> None:
        self.get(code).name = text(name)
        self.session.flush()

    def delete(self, code: int) -> None:
        self.session.delete(self.get(code))
        self.session.flush()


class ProductRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(
        self,
        name: str,
        category_id: int,
        price: Decimal,
        quantity: int,
        description: str | None = None,
    ) -> Product:
        if type(quantity) is not int or quantity < 0:
            raise ValueError("Хибна кількість")
        obj = Product(
            name=text(name),
            category_id=category_id,
            price=cents(price),
            quantity=quantity,
            description=description,
        )
        self.session.add(obj)
        self.session.flush()
        return obj

    def get(self, code: int) -> Product:
        if type(code) is not int or code <= 0:
            raise ValueError("Хибний код товару")
        obj = self.session.get(Product, code)
        if obj is None:
            raise LookupError("Товар не знайдено")
        return obj

    def update(self, code: int, price: Decimal, quantity: int) -> Product:
        if type(quantity) is not int or quantity < 0:
            raise ValueError("Хибна кількість")
        obj = self.get(code)
        obj.price = cents(price)
        obj.quantity = quantity
        self.session.flush()
        return obj

    def delete(self, code: int) -> None:
        self.session.delete(self.get(code))
        self.session.flush()

    def search(self, name: str = "", category: str = "") -> list[Product]:
        query = select(Product).options(joinedload(Product.category))
        if name.strip():
            query = query.where(func.instr(func.fold(Product.name), name.strip().casefold()) > 0)
        if category.strip():
            query = query.join(Product.category).where(
                func.fold(Category.name) == category.strip().casefold()
            )
        return list(self.session.scalars(query.order_by(Product.id)))

    def stock_value(self) -> Decimal:
        query = select(func.sum(Product.price * Product.quantity))
        return Decimal(self.session.scalar(query) or 0) / 100

    def most_expensive(self) -> Product | None:
        query = select(Product).order_by(Product.price.desc(), Product.id)
        return self.session.scalar(query.limit(1))

    def decrease(self, code: int, units: int) -> int | None:
        if type(units) is not int or units <= 0:
            raise ValueError("Потрібна додатна кількість")
        stmt = (
            update(Product)
            .where(Product.id == code, Product.quantity >= units)
            .values(quantity=Product.quantity - units)
            .returning(Product.quantity)
        )
        return self.session.scalar(stmt)
