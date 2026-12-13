import pytest

from database.connection import InventoryError


def test_create_search_and_update_product(system, product):
    _, _, admin, catalog, _, report = system
    category = catalog.categories(admin)[0]["id"]
    assert catalog.products(admin, "abc", category)[0]["purchase"] == 10050
    assert not catalog.products(admin, "%")
    catalog.save_product(admin, "NEW-2", "Updated hub", category, "Updated description",
                         "110.01", "134", 4, record=product)
    row = catalog.products(admin, "Updated")[0]
    assert (row["purchase"], row["minimum"], row["quantity"]) == (11001, 4, 10)
    assert report.history(admin)[0]["product"] == "USB hub"


def test_duplicate_sku_is_case_insensitive(system, product):
    _, _, admin, catalog, _, _ = system
    category = catalog.categories(admin)[0]["id"]
    with pytest.raises(InventoryError, match="SKU already exists"):
        catalog.save_product(admin, "abc-123", "Another", category, "", 2, 3, 1)


@pytest.mark.parametrize("price,opening,minimum", [("-1", 0, 0), ("5.001", 0, 0),
                                                   (1, "-5", 0), (1, 0, "1.5")])
def test_invalid_product_numbers(system, price, opening, minimum):
    _, _, admin, catalog, _, _ = system
    category = catalog.save_category(admin, "Hardware")
    with pytest.raises(InventoryError):
        catalog.save_product(admin, "SKU", "Hardware item", category, "", price, 3, minimum,
                             opening=opening)
    assert not catalog.products(admin)


def test_category_validation_and_referential_integrity(system, product):
    _, _, admin, catalog, _, _ = system
    item = catalog.categories(admin)[0]["id"]
    with pytest.raises(InventoryError):
        catalog.save_category(admin, " ")
    with pytest.raises(InventoryError, match="already exists"):
        catalog.save_category(admin, "equipment")
    with pytest.raises(InventoryError, match="record is in use"):
        catalog.delete(admin, "Categories", item)
    catalog.save_category(admin, "Accessories", item)
    unused = catalog.save_category(admin, "Unused")
    catalog.delete(admin, "Categories", unused)
    assert [r["name"] for r in catalog.categories(admin)] == ["Accessories"]


def test_supplier_crud_and_validation(system):
    _, _, admin, catalog, _, _ = system
    with pytest.raises(InventoryError, match="email"):
        catalog.save_supplier(admin, "Supplier", email="broken@")
    with pytest.raises(InventoryError, match="phone"):
        catalog.save_supplier(admin, "Supplier", phone="abc")
    record = catalog.save_supplier(admin, "Electronics Ltd", "Buyer", "+92 300 1234567",
                                   "sales@example.com", "Kamra")
    assert catalog.suppliers(admin, "BUYER")[0]["id"] == record
    catalog.save_supplier(admin, "Revised supplier", record=record)
    assert catalog.suppliers(admin)[0]["name"] == "Revised supplier"
    catalog.delete(admin, "Suppliers", record)
    assert not catalog.suppliers(admin)


def test_product_removal_preserves_transactions(system, product):
    _, _, admin, catalog, stock, reports = system
    with pytest.raises(InventoryError, match="zero stock"):
        catalog.delete(admin, "Products", product)
    stock.move(admin, product, "OUT", 10)
    catalog.delete(admin, "Products", product)
    assert not catalog.products(admin)
    assert len(reports.history(admin)) == 2
    category = catalog.categories(admin)[0]["id"]
    fresh = catalog.save_product(admin, "FRESH", "No history", category, "", 0, 0, 0)
    catalog.delete(admin, "Products", fresh)
    assert not catalog.products(admin)
