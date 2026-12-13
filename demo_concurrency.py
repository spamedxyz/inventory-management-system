"""Force a reproducible lock order while both requests are in flight."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event

from database.connection import Database, InventoryError
from database.initialization import initialize
from modules.authentication import Auth, DEFAULT_PASSWORD
from modules.catalog import Catalog
from modules.reports import Reports
from modules.stock_management import Stock


def race(db, auth, product, employee_a, employee_b):
    start = Barrier(2)
    writer_has_lock = Event()
    second_request_ready = Event()

    class OrderedDatabase(Database):
        def __init__(self, first):
            super().__init__(db.path)
            self.first = first

        @contextmanager
        def connect(self, write=False):
            if write and not self.first:
                if not writer_has_lock.wait(5):
                    raise RuntimeError("First writer did not acquire its transaction.")
                second_request_ready.set()
            with super().connect(write=write) as conn:
                if write and self.first:
                    writer_has_lock.set()
                    if not second_request_ready.wait(5):
                        raise RuntimeError("Second request did not arrive.")
                yield conn

    def issue(session, quantity, first):
        start.wait(timeout=5)
        try:
            balance = Stock(OrderedDatabase(first), auth).move(session, product, "OUT", quantity)
            return True, f"Accepted. Remaining stock: {balance}."
        except InventoryError as error:
            return False, f"Rejected. {error}"

    with ThreadPoolExecutor(max_workers=2) as workers:
        request_a = workers.submit(issue, employee_a, 7, True)
        request_b = workers.submit(issue, employee_b, 6, False)
        return request_a.result(), request_b.result()


def main():
    with TemporaryDirectory(prefix="inventory-race-") as folder:
        db = Database(Path(folder) / "demo.sqlite3")
        initialize(db)
        auth = Auth(db)
        admin = auth.login("admin", DEFAULT_PASSWORD)
        auth.change_password(admin, DEFAULT_PASSWORD, "RaceAdmin!2026")
        admin = auth.login("admin", "RaceAdmin!2026")
        actors = []
        for name in ("employee_a", "employee_b"):
            auth.create_user(admin, name, "DemoStart!2026")
            actor = auth.login(name, "DemoStart!2026")
            auth.change_password(actor, "DemoStart!2026", "DemoChanged!2026")
            actors.append(auth.login(name, "DemoChanged!2026"))
        catalog = Catalog(db, auth)
        category = catalog.save_category(admin, "Demo")
        product = catalog.save_product(admin, "RACE-001", "Demo item", category, "", "100", "150", 2,
                                       opening=10)
        print("Initial stock: 10")
        print("Simultaneous requests: Employee A issues 7 | Employee B issues 6")
        a, b = race(db, auth, product, *actors)
        print(f"Employee A: {a[1]}\nEmployee B: {b[1]}")
        balance = catalog.products(admin)[0]["quantity"]
        rows = Reports(db, auth).history(admin, "OUT")
        print(f"Final stock: {balance}\nCommitted stock-out rows: {len(rows)}")
        passed = a[0] and not b[0] and balance == 3 and len(rows) == 1 and rows[0]["amount"] == 7
        print("PASS" if passed else "FAIL")
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
