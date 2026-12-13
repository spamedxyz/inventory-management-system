import pytest

from database.connection import Database, InventoryError
from database.initialization import initialize
from modules.authentication import Auth, DEFAULT_PASSWORD, hash_password, verify_password
from modules.catalog import Catalog


def test_password_is_salted_and_verified():
    first = hash_password("a test password")
    assert first != hash_password("a test password")
    assert verify_password("a test password", first)
    assert not verify_password("wrong", first)


def test_default_login_requires_change_and_restart_preserves_password(tmp_path):
    db = Database(tmp_path / "auth.sqlite3")
    initialize(db)
    auth = Auth(db)
    session = auth.login("ADMIN", DEFAULT_PASSWORD)
    with pytest.raises(InventoryError, match="temporary password"):
        Catalog(db, auth).categories(session)
    with pytest.raises(InventoryError, match="Current password"):
        auth.change_password(session, "wrong", "NewPassword!2026")
    auth.change_password(session, DEFAULT_PASSWORD, "NewPassword!2026")
    initialize(db)
    with pytest.raises(InventoryError, match="Invalid"):
        auth.login("admin", DEFAULT_PASSWORD)
    with pytest.raises(InventoryError, match="Sign in"):
        auth.require(session)
    current = auth.login("admin", "NewPassword!2026")
    assert current.role == "admin" and not current.must_change
    auth.logout(current)
    with pytest.raises(InventoryError, match="Sign in"):
        auth.require(current)


def test_employee_cannot_edit_catalog_or_create_users(system, product):
    _, auth, admin, catalog, stock, _ = system
    auth.create_user(admin, "clerk", "Temporary!123")
    session = auth.login("clerk", "Temporary!123")
    auth.change_password(session, "Temporary!123", "Permanent!123")
    session = auth.login("clerk", "Permanent!123")
    assert catalog.products(session)[0]["id"] == product
    assert stock.move(session, product, "OUT", 1) == 9
    with pytest.raises(InventoryError, match="Administrator"):
        catalog.save_category(session, "Unauthorized")
    with pytest.raises(InventoryError, match="Administrator"):
        auth.create_user(session, "other", "Temporary!123")
