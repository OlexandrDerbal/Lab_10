import re

from domain_app.dto import from_data
from domain_app.models import InventoryItem

from .exceptions import RecordValidationError
from .models import Policy


def integer(text: str, field: str) -> int:
    try:
        value = int(text)
    except ValueError as error:
        raise RecordValidationError(f"{field}: потрібне ціле число") from error
    if not re.fullmatch(r"-?[0-9]{1,12}", text):
        raise RecordValidationError(f"{field}: хибний формат")
    return value


def validate(row: dict[str, str], policy: Policy) -> InventoryItem:
    if "_extra" in row:
        raise RecordValidationError("Зайві поля")
    code = integer(row["product_id"].strip(), "ID")
    qty = integer(row["quantity"].strip(), "Кількість")
    name = row["name"].strip()
    price = row["price"].strip()
    key = row["category"].strip().casefold()
    category = next((c for c in policy.categories if c.casefold() == key), None)
    if code <= 0 or not name:
        raise RecordValidationError("Перевірте ID та назву")
    if category is None:
        raise RecordValidationError("Недозволена категорія")
    if not re.fullmatch(r"[0-9]{1,12}([.][0-9]{1,2})?", price):
        raise RecordValidationError("Ціна має бути від нуля з точністю до копійки")
    if qty < 0:
        raise RecordValidationError("Від’ємна кількість")
    return from_data(
        {"id": code, "name": name, "category": category, "price": price, "quantity": qty}
    )
