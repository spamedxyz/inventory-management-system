import pytest

from database.connection import Database
from database.initialization import initialize
from modules.authentication import Auth, DEFAULT_PASSWORD
from modules.catalog import Catalog
from modules.reports import Reports
from modules.stock_management import Stock

PASSWORD = "TestAdmin!2026"


@pytest.fixture(scope="session")
def template(tmp_path_factory):
    db = Database(tmp_path_factory.mktemp("inventory") / "template.sqlite3")
    initialize(db)
    auth = Auth(db)
    session = auth.login("admin", DEFAULT_PASSWORD)
    auth.change_password(session, DEFAULT_PASSWORD, PASSWORD)
    return db.path.read_bytes()


@pytest.fixture
def system(tmp_path, template):
    db = Database(tmp_path / "test.sqlite3")
    db.path.write_bytes(template)
    auth = Auth(db)
    session = auth.login("admin", PASSWORD)
    return db, auth, session, Catalog(db, auth), Stock(db, auth), Reports(db, auth)


@pytest.fixture
def product(system):
    _, _, admin, catalog, _, _ = system
    category = catalog.save_category(admin, "Equipment")
    return catalog.save_product(admin, "ABC-123", "USB hub", category, "Four ports", "100.50",
                                "130.10", 3, opening=10)
