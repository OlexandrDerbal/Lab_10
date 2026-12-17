from .models import InventoryItem, Product
from .protocols import Repository
from .value_objects import ZERO, Money


class StoreCatalog:
    def __init__(self, repo: Repository[InventoryItem]) -> None:
        self._repo = repo

    def add(self, item: InventoryItem) -> None:
        self._repo.add(item)

    def get(self, code: int) -> InventoryItem:
        if type(code) is not int or code <= 0:
            raise ValueError("Код має бути додатним цілим числом")
        return self._repo.get(code)

    def restock(self, code: int, units: int) -> None:
        if type(units) is not int or units <= 0:
            raise ValueError("Поповнення має бути додатним")
        self.get(code).quantity += units

    def search(self, name: str = "", category: str = "") -> list[Product]:
        text = name.strip().casefold()
        key = category.strip().casefold()
        return [
            item.product
            for item in self._repo.all()
            if text in item.product.name.casefold()
            and (not key or item.product.category.name.casefold() == key)
        ]

    @property
    def value(self) -> Money:
        return sum((item.value for item in self._repo.all()), ZERO)

    def most_expensive(self) -> Product | None:
        return max(self.search(), key=lambda p: p.price, default=None)
