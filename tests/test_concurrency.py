from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from database.connection import InventoryError
from demo_concurrency import race


def test_ordered_demo(system, product):
    db, auth, admin, catalog, _, reports = system
    a, b = race(db, auth, product, admin, admin)
    assert a[0] and not b[0] and "Insufficient stock" in b[1]
    assert catalog.products(admin)[0]["quantity"] == 3
    assert [row["amount"] for row in reports.history(admin, "OUT")] == [7]


def test_unordered_race_allows_exactly_one_commit(system, product):
    _, _, admin, catalog, stock, reports = system
    ready = Barrier(2)

    def attempt(amount):
        ready.wait(timeout=5)
        try:
            stock.move(admin, product, "OUT", amount)
        except InventoryError as error:
            assert "Insufficient stock" in str(error)
            return 0
        return amount

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, (7, 6)))
    assert results.count(0) == 1
    assert catalog.products(admin)[0]["quantity"] == 10 - sum(results)
    assert [row["amount"] for row in reports.history(admin, "OUT")] == [sum(results)]
