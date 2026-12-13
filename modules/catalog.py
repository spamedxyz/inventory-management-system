import re

from database.connection import InventoryError
from modules.validation import cents, required, units

PRODUCTS = """SELECT p.*, c.name AS category FROM products p
              JOIN categories c ON c.id=p.category_id WHERE p.archived=0"""


class Catalog:
    def __init__(self, db, auth):
        self.db = db
        self.auth = auth

    def products(self, session, search="", category=None):
        self.auth.require(session)
        with self.db.connect() as conn:
            return conn.execute(PRODUCTS + """
              AND (? IS NULL OR p.category_id=?)
              AND (instr(lower(p.name),lower(?)) OR instr(lower(p.sku),lower(?)))
              ORDER BY p.name,p.id""", (category, category, search, search)).fetchall()

    def categories(self, session):
        self.auth.require(session)
        with self.db.connect() as conn:
            return conn.execute("SELECT * FROM categories ORDER BY name").fetchall()

    def suppliers(self, session, search=""):
        self.auth.require(session)
        with self.db.connect() as conn:
            return conn.execute("""SELECT * FROM suppliers
                WHERE instr(lower(name || ' ' || contact || ' ' || phone || ' ' || email),lower(?))
                ORDER BY name,id""", (search,)).fetchall()

    def save_category(self, session, name, record=None):
        self.auth.require(session, admin=True)
        name = required(name, "Category name")
        with self.db.connect(write=True) as conn:
            if record is None:
                return conn.execute("INSERT INTO categories(name) VALUES(?)", (name,)).lastrowid
            conn.execute("UPDATE categories SET name=? WHERE id=?", (name, record))
            return record

    def save_supplier(self, session, name, contact="", phone="", email="", address="", record=None):
        self.auth.require(session, admin=True)
        name = required(name, "Supplier name")
        contact, phone, email, address = (v.strip() for v in (contact, phone, email, address))
        if phone and (not re.fullmatch(r"\+?[0-9() .-]{7,24}", phone)
                      or not 7 <= sum(c.isdigit() for c in phone) <= 15):
            raise InventoryError("Enter a valid phone number.")
        if email and (len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)):
            raise InventoryError("Enter a valid email address.")
        if len(contact) > 120 or len(address) > 500:
            raise InventoryError("Contact or address is too long.")
        values = (name, contact, phone, email, address)
        with self.db.connect(write=True) as conn:
            if record is None:
                return conn.execute("""INSERT INTO suppliers(name,contact,phone,email,address)
                                       VALUES(?,?,?,?,?)""", values).lastrowid
            conn.execute("UPDATE suppliers SET name=?,contact=?,phone=?,email=?,address=? WHERE id=?",
                         (*values, record))
            return record

    def save_product(self, session, sku, name, category_id, description, purchase, selling, minimum,
                     opening=0, record=None):
        self.auth.require(session, admin=True)
        values = (required(sku, "SKU", 48), required(name, "Product name"),
                  category_id, description.strip(), cents(purchase, "Purchase price"),
                  cents(selling, "Selling price"), units(minimum, "Minimum stock"))
        opening = units(opening, "Opening stock")
        if len(description) > 1000:
            raise InventoryError("Description must be at most 1,000 characters.")
        if record is not None and opening:
            raise InventoryError("Use Stock In or Stock Out to adjust existing inventory.")
        with self.db.connect(write=True) as conn:
            if record is None:
                record = conn.execute("""INSERT INTO products
                    (sku,name,category_id,description,purchase,selling,minimum,quantity)
                    VALUES(?,?,?,?,?,?,?,?)""", (*values, opening)).lastrowid
                if opening:
                    conn.execute("""INSERT INTO transactions
                        (product_id,sku,product_name,kind,amount,previous,updated,user_id,notes)
                        VALUES(?,?,?,'IN',?,0,?,?,'Opening stock')""",
                                 (record, values[0], values[1], opening, opening, session.id))
            else:
                result = conn.execute("""UPDATE products SET sku=?,name=?,category_id=?,description=?,
                    purchase=?,selling=?,minimum=? WHERE id=? AND archived=0""", (*values, record))
                if result.rowcount != 1:
                    raise InventoryError("The product is no longer available.")
            return record

    def delete(self, session, entity, record):
        self.auth.require(session, admin=True)
        statements = {
            "Categories": "DELETE FROM categories WHERE id=?",
            "Suppliers": "DELETE FROM suppliers WHERE id=?",
        }
        with self.db.connect(write=True) as conn:
            if entity == "Products":
                product = conn.execute("SELECT quantity FROM products WHERE id=? AND archived=0",
                                       (record,)).fetchone()
                if product is None or product["quantity"]:
                    raise InventoryError("Only active products with zero stock can be removed.")
                history = conn.execute("SELECT 1 FROM transactions WHERE product_id=? LIMIT 1",
                                       (record,)).fetchone()
                statement = ("UPDATE products SET archived=1 WHERE id=?" if history
                             else "DELETE FROM products WHERE id=?")
                conn.execute(statement, (record,))
            else:
                conn.execute(statements[entity], (record,))
