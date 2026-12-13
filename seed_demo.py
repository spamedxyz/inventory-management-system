"""Populate a separate sample database. Existing files are preserved."""
import argparse
from pathlib import Path

from database.connection import Database
from database.initialization import initialize
from modules.authentication import Auth, DEFAULT_PASSWORD
from modules.catalog import Catalog
from modules.stock_management import Stock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("demo_data/sample.sqlite3"))
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb"):
            pass
    except FileExistsError:
        parser.error(f"Output already exists: {path}")
    try:
        db = Database(path)
        initialize(db)
        auth = Auth(db)
        session = auth.login("admin", DEFAULT_PASSWORD)
        auth.change_password(session, DEFAULT_PASSWORD, "SampleAdmin!2026")
        session = auth.login("admin", "SampleAdmin!2026")
        catalog = Catalog(db, auth)
        office = catalog.save_category(session, "Office supplies")
        equipment = catalog.save_category(session, "IT equipment")
        supplier = catalog.save_supplier(session, "Kamra Office Supplies", "Demo Contact", "",
                                         "orders@example.com", "Kamra")
        for sku, name, category, price, retail, quantity, minimum in (
            ("OFF-001", "A4 paper ream", office, "790", "950", 42, 10),
            ("OFF-002", "Black ballpoint pen", office, "25", "40", 8, 12),
            ("IT-001", "USB-C hub", equipment, "4150", "4990", 14, 4),
            ("IT-002", "Wireless mouse", equipment, "1390", "1790", 3, 5),
        ):
            product = catalog.save_product(session, sku, name, category, "", price, retail, minimum)
            Stock(db, auth).move(session, product, "IN", quantity, supplier, "Demo receipt")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    print(f"Sample database created at {path.resolve()}")


if __name__ == "__main__":
    main()
