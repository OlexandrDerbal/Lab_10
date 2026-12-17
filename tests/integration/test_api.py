import asyncio

import httpx
import pytest
import pytest_asyncio

from store_api.api import create_app
from store_api.client import batch
from store_db.database import engine_for, sessions
from store_db.main import seed
from store_db.models import Base

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest_asyncio.fixture
async def api(tmp_path):
    path = tmp_path / "api.sqlite3"
    engine = engine_for(path)
    Base.metadata.create_all(engine)
    with sessions(engine).begin() as session:
        seed(session)
    engine.dispose()
    app = create_app(path)
    transport = httpx.ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=transport, base_url="http://shop") as client:
            app.state.client = client
            yield client


async def test_crud(api):
    item = dict(name="Чохол", category_id=2, price="250.00", quantity=5)
    result = await api.post("/products", json=item)
    assert result.status_code == 201
    url = f"/products/{result.json()['id']}"
    assert (await api.get(url)).json()["name"] == "Чохол"
    changed = await api.patch(url, json={"price": "275.50"})
    assert changed.json()["quantity"] == 5
    assert changed.json()["price"] == "275.50"
    assert (await api.patch(url, json={"quantity": 0})).json()["quantity"] == 0
    deleted = await api.delete(url)
    assert deleted.status_code == 204 and not deleted.content
    assert (await api.get(url)).status_code == 404


async def test_search(api):
    res = await api.get("/products", params={"name": "МИШ", "category": "техніка"})
    assert [p["id"] for p in res.json()] == [1]
    assert [p["id"] for p in (await api.get("/categories/3/products")).json()] == [4, 5]
    assert (await api.get("/products?offset=1&limit=1")).json()[0]["id"] == 2
    assert (await api.get("/categories/99/products")).status_code == 404


async def test_purchase(api):
    total = (await api.get("/summary")).json()
    assert total["stock_value"] == "5912.00"
    assert total["most_expensive"]["id"] == 2
    url = "/products/1/purchase"
    assert (await api.post(url, json={"quantity": 2})).json()["remaining"] == 2
    assert (await api.post(url, json={"quantity": 3})).status_code == 409
    assert (await api.get("/products/1")).json()["quantity"] == 2
    assert (await api.get("/summary")).json()["stock_value"] == "5011.00"


async def test_validation(api):
    for patch in [
        {},
        {"price": -1},
        {"quantity": True},
        {"price": "1.234"},
        {"quantity": None},
        {"quantity": -1},
        {"id": 8},
    ]:
        assert (await api.patch("/products/1", json=patch)).status_code == 422
    assert (await api.post("/products/1/purchase", json={"quantity": 0})).status_code == 422
    item = dict(name=" ", category_id=99, price=1, quantity=1)
    assert (await api.post("/products", json=item)).status_code == 422
    item["name"] = "Чохол"
    assert (await api.post("/products", json=item)).status_code == 404
    for url in ["/products/0", "/products?limit=0", "/batch?ids=1&retries=4"]:
        assert (await api.get(url)).status_code == 422


async def test_batch(api):
    rows = (await api.get("/batch?ids=3&ids=99&ids=1")).json()
    assert [r["id"] for r in rows] == [3, 99, 1]
    assert [r["status"] for r in rows] == [200, 404, 200]
    assert rows[1]["attempts"] == 1
    assert rows[2]["product"]["name"] == "Миша"


async def test_retry(api):
    sample = (await api.get("/products/1")).json()
    calls = 0

    async def reply(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(200, json=sample)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(reply), base_url="http://shop"
    ) as client:
        (row,) = await batch(client, [1], asyncio.Semaphore(3), 1, 2)
        assert (row.status, row.attempts, calls) == (200, 2, 2)


async def test_timeout():
    async def slow(request):
        await asyncio.sleep(1)
        return httpx.Response(200)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(slow), base_url="http://shop"
    ) as client:
        (row,) = await batch(client, [1], asyncio.Semaphore(3), 0.01, 1)
        assert (row.status, row.attempts) == (504, 2)


async def test_semaphore():
    active = peak = 0

    async def count(request):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.02)
        active -= 1
        return httpx.Response(404)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(count), base_url="http://shop"
    ) as client:
        await batch(client, list(range(1, 10)), asyncio.Semaphore(3), 1, 0)
    assert peak == 3
