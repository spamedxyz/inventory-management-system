import csv

import pytest

from database.connection import InventoryError
from modules.reports import REPORTS, export_csv


def test_reports_filter_dates_and_export(system, product, tmp_path):
    _, _, admin, _, stock, reports = system
    stock.move(admin, product, "OUT", 8, notes="=1+1")
    rows = reports.generate(admin, "Stock out")
    day = rows[0]["created"][:10]
    assert len(reports.generate(admin, "Stock out", day, day)) == 1
    assert not reports.generate(admin, "Stock out", "1900-01-01", "1900-01-01")
    with pytest.raises(InventoryError, match="YYYY-MM-DD"):
        reports.history(admin, start="09/12/2026")
    with pytest.raises(InventoryError, match="Start date"):
        reports.history(admin, start="2026-01-01", end="2025-01-01")
    assert reports.generate(admin, "Low stock")[0]["quantity"] == 2
    assert reports.generate(admin, "Complete inventory")[0]["purchase"] == 10050
    path = tmp_path / "report.csv"
    export_csv(path, REPORTS["Stock out"], rows)
    with path.open(encoding="utf-8-sig", newline="") as source:
        [record] = list(csv.DictReader(source))
    assert record["kind"] == "STOCK OUT" and record["notes"] == "'=1+1"
