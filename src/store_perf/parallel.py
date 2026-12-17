import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures import Executor, ThreadPoolExecutor
from threading import Barrier, Lock, Thread
from itertools import chain

from .catalog import Catalog, reprice, stock


def race(protected: bool) -> int:
    quantity = 10
    lock = Lock()
    barrier = Barrier(2)

    def buy() -> None:
        nonlocal quantity
        if protected:
            with lock:
                quantity -= 1
        else:
            previous = quantity
            barrier.wait()  # обидва читання відбуваються до записів
            quantity = previous - 1

    threads = [Thread(target=buy) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return quantity


def threaded(n: int) -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=n)


def parallel(pool: Executor, rows: Catalog, n: int, op: str) -> int | list[int]:
    step = max(1, (len(rows) + n - 1) // n)
    parts = (rows[i : i + step] for i in range(0, len(rows), step))
    if op == "stock":
        return sum(pool.map(stock, parts))
    if op == "reprice":
        return list(chain.from_iterable(pool.map(reprice, parts)))
    raise ValueError(op)


def processes(n: int) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=n, mp_context=mp.get_context("spawn"))
