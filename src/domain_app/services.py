from .catalog import StoreCatalog
from .models import Cart, InsufficientStock
from .pricing import DiscountPolicy
from .protocols import Notifier
from .value_objects import Money


class ConsoleNotifier:
    def send(self, message: str) -> None:
        print(message)


class CheckoutService:
    def __init__(self, catalog: StoreCatalog, policy: DiscountPolicy, notifier: Notifier) -> None:
        self.catalog = catalog
        self.policy = policy
        self.notifier = notifier

    def checkout(self, cart: Cart) -> Money:
        if not cart:
            raise ValueError("Кошик порожній")
        changes = []
        for line in cart:
            item = self.catalog.get(line.product.id)
            if item.product != line.product:
                raise ValueError("Дані товару змінилися")
            if line.units > item.quantity:
                raise InsufficientStock(f"Недостатньо товару: {item.product.name}")
            changes.append((item, line.units))
        payable = self.policy.apply(cart.total)
        for item, units in changes:
            item.quantity -= units
        cart.clear()
        self.notifier.send(f"{cart.customer.name}, до сплати {payable}")
        return payable
