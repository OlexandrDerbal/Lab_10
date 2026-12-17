import asyncio

from pydantic import ValidationError
from .schemas import Result
import httpx

from .schemas import ProductOut


async def fetch(client: httpx.AsyncClient, code: int, timeout: float) -> ProductOut:
    response = await client.get(f"/products/{code}", timeout=timeout)
    response.raise_for_status()
    return ProductOut.model_validate(response.json())


async def load(
    client: httpx.AsyncClient, code: int, gate: asyncio.Semaphore, timeout: float, retries: int
) -> Result:
    for attempt in range(1, retries + 2):
        try:
            async with gate:
                async with asyncio.timeout(timeout):
                    product = await fetch(client, code, timeout)
            return Result(id=code, status=200, attempts=attempt, product=product)
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            if status not in (429, 500, 502, 503, 504):
                break
        except (TimeoutError, httpx.TimeoutException):
            status = 504
        except httpx.TransportError:
            status = 502
        except (ValidationError, ValueError):
            status = 502
            break
        if attempt <= retries:
            await asyncio.sleep(0.1 * 2 ** (attempt - 1))
    return Result(id=code, status=status, attempts=attempt)


async def batch(
    client: httpx.AsyncClient, ids: list[int], gate: asyncio.Semaphore, timeout: float, retries: int
) -> list[Result]:
    tasks = [asyncio.create_task(load(client, i, gate, timeout, retries)) for i in ids]
    return list(await asyncio.gather(*tasks))
