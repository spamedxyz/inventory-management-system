import pytest

from database.connection import InventoryError


def test_receipt_issue_and_history(system, product):
    db, _, admin, catalog, stock, reports = system
    supplier = catalog.save_supplier(admin, "Campus supply")
    assert stock.move(admin, product, "IN", 4, supplier, "Delivery 100") == 14
    assert stock.move(admin, product, "OUT", 11, notes="Issued to lab") == 3
    out, receipt, opening = reports.history(admin)
    assert (out["previous"], out["updated"], out["user"], out["notes"]) == (14, 3, "admin", "Issued to lab")
    assert receipt["supplier"] == "Campus supply"
    assert opening["previous"] == 0
    metrics, low, _ = reports.dashboard(admin)
    assert metrics == (1, 1, 1, 3, 30150, 1)
    assert low[0]["id"] == product
    with pytest.raises(InventoryError):
        catalog.delete(admin, "Suppliers", supplier)
    with pytest.raises(InventoryError):
        with db.connect(write=True) as connection:
            connection.execute("DELETE FROM transactions WHERE id=?", (out["id"],))
    assert len(reports.history(admin)) == 3


@pytest.mark.parametrize("amount", ["0", "-1", "1.5", "11"])
def test_invalid_issue_leaves_balance_unchanged(system, product, amount):
    _, _, admin, catalog, stock, reports = system
    with pytest.raises(InventoryError):
        stock.move(admin, product, "OUT", amount)
    assert catalog.products(admin)[0]["quantity"] == 10
    assert not reports.history(admin, "OUT")


def test_failed_ledger_insert_rolls_back_balance(system, product):
    _, _, admin, catalog, stock, reports = system
    with pytest.raises(InventoryError):
        stock.move(admin, product, "IN", 5, supplier_id=999)
    assert catalog.products(admin)[0]["quantity"] == 10
    assert len(reports.history(admin)) == 1


def test_database_rejects_negative_balance(system, product):
    db, _, admin, catalog, _, _ = system
    with pytest.raises(InventoryError):
        with db.connect(write=True) as connection:
            connection.execute("UPDATE products SET quantity=-1 WHERE id=?", (product,))
    assert catalog.products(admin)[0]["quantity"] == 10
