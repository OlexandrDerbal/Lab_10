import httpx
import pytest
from pydantic import ValidationError

from online_store.api import create_app
from online_store.config import Settings, get_settings
from online_store.setup_db import initialize


def test_settings(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    settings = Settings()
    assert settings.path.name == "local.db"
    assert settings.app_env == "production" and settings.log_level == "WARNING"
    assert "local.db" not in repr(settings)
    for bad in ["sqlite:///:memory:", "sqlite:///", "invalid"]:
        with pytest.raises(ValidationError):
            Settings(database_url=bad)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_release(tmp_path, monkeypatch):
    path = tmp_path / "data" / "shop.sqlite3"
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + path.as_posix())
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    try:
        app = create_app()
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                assert (await client.get("/health")).status_code == 503
                initialize(True)
                assert (await client.get("/health")).json() == {
                    "status": "ok",
                    "environment": "test",
                }
                assert (await client.get("/price-preview")).json()[0]["price_cents"] == 47303
                assert (await client.get("/products/1")).json()["price"] == "450.50"
                result = await client.post("/products/1/purchase", json={"quantity": 2})
                assert result.json()["remaining"] == 2
                initialize(True)
                assert (await client.get("/products/1")).json()["quantity"] == 2
                assert len((await client.get("/products")).json()) == 6
                assert (await client.get("/docs")).status_code == 200
                assert (await client.get("/openapi.json")).json()["info"]["version"] == "1.0.0"
    finally:
        get_settings.cache_clear()
