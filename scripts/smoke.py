"""Перевірка нового демонстраційного тому CI до та після перезапуску."""

import json
import sys
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"


def read(path):
    with urlopen(base + path, timeout=10) as response:
        return json.load(response)


if __name__ == "__main__":
    assert read("/health") == {"status": "ok", "environment": "production"}
    if sys.argv[1] == "buy":
        assert read("/products/1")["quantity"] == 4
        request = Request(
            base + "/products/1/purchase",
            data=b'{"quantity":2}',
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=10) as result:
            assert json.load(result)["remaining"] == 2
    assert read("/products/1")["quantity"] == 2
    assert read("/summary")["stock_value"] == "5011.00"
    print("OK", sys.argv[1], "quantity=2, stock_value=5011.00")
