import csv
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from database.connection import InventoryError
from modules.catalog import PRODUCTS

HISTORY = """SELECT t.id,t.sku,t.product_name AS product,t.kind,t.amount,t.previous,t.updated,
             u.username AS user, s.name AS supplier,t.created,t.notes FROM transactions t
             JOIN users u ON u.id=t.user_id LEFT JOIN suppliers s ON s.id=t.supplier_id"""
PRODUCT_HEADERS = ("id", "sku", "name", "category", "description", "purchase", "selling",
                   "quantity", "minimum", "created")
HISTORY_HEADERS = ("id", "sku", "product", "kind", "amount", "previous", "updated", "user",
                   "supplier", "created", "notes")
REPORTS = {"Complete inventory": PRODUCT_HEADERS, "Low stock": PRODUCT_HEADERS,
           "Stock in": HISTORY_HEADERS, "Stock out": HISTORY_HEADERS,
           "Suppliers": ("id", "name", "contact", "phone", "email", "address")}


class Reports:
    def __init__(self, db, auth):
        self.db = db
        self.auth = auth

    def dashboard(self, session):
        self.auth.require(session)
        with self.db.connect() as conn:
            products = conn.execute(PRODUCTS + " ORDER BY p.quantity,p.name").fetchall()
            metrics = (len(products), conn.execute("SELECT count(*) FROM categories").fetchone()[0],
                       conn.execute("SELECT count(*) FROM suppliers").fetchone()[0],
                       sum(p["quantity"] for p in products),
                       sum(p["quantity"] * p["purchase"] for p in products))
            low = [p for p in products if p["quantity"] <= p["minimum"]]
            recent = conn.execute(HISTORY + " ORDER BY t.id DESC LIMIT 8").fetchall()
        return (*metrics, len(low)), low, recent

    def history(self, session, kind=None, start="", end="", search=""):
        self.auth.require(session)
        for value in (start, end):
            if value:
                try:
                    if date.fromisoformat(value).isoformat() != value:
                        raise ValueError
                except ValueError as error:
                    raise InventoryError("Dates must use YYYY-MM-DD.") from error
        if start and end and start > end:
            raise InventoryError("Start date must be on or before end date.")
        with self.db.connect() as conn:
            return conn.execute(HISTORY + """ WHERE (? IS NULL OR t.kind=?)
                AND (?='' OR t.created>=?) AND (?='' OR t.created<=? || ' 23:59:59')
                AND instr(lower(t.sku || ' ' || t.product_name || ' ' || u.username),lower(?))
                ORDER BY t.id DESC""", (kind, kind, start, start, end, end, search)).fetchall()

    def generate(self, session, name, start="", end=""):
        self.auth.require(session)
        if name in ("Stock in", "Stock out"):
            return self.history(session, "IN" if name == "Stock in" else "OUT", start, end)
        with self.db.connect() as conn:
            if name == "Suppliers":
                return conn.execute("SELECT * FROM suppliers ORDER BY name,id").fetchall()
            condition = " AND p.quantity<=p.minimum" if name == "Low stock" else ""
            return conn.execute(PRODUCTS + condition + " ORDER BY p.name,p.id").fetchall()


def cell(row, key):
    value = row[key]
    if value is None:
        return ""
    if key in ("purchase", "selling"):
        return f"{value // 100}.{value % 100:02}"
    if key == "kind":
        return f"STOCK {value}"
    return value


def export_csv(path, headers, rows):
    path = Path(path)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", delete=False,
                                dir=path.parent) as output:
            temporary = Path(output.name)
            writer = csv.writer(output)
            writer.writerow(headers)
            for row in rows:
                values = [cell(row, key) for key in headers]
                writer.writerow(["'" + v if isinstance(v, str) and
                                 v.lstrip().startswith(("=", "+", "-", "@")) else v for v in values])
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
