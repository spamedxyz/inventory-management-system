from database.connection import InventoryError
from modules.validation import units


class Stock:
    def __init__(self, db, auth):
        self.db = db
        self.auth = auth

    def move(self, session, product_id, kind, amount, supplier_id=None, notes=""):
        self.auth.require(session)
        amount = units(amount, minimum=1)
        if kind not in ("IN", "OUT") or (kind == "OUT" and supplier_id is not None):
            raise InventoryError("Invalid movement type or supplier.")
        notes = notes.strip()
        if len(notes) > 1000:
            raise InventoryError("Notes must be at most 1,000 characters.")
        with self.db.connect(write=True) as conn:
            product = conn.execute("SELECT * FROM products WHERE id=? AND archived=0",
                                   (product_id,)).fetchone()
            if not product:
                raise InventoryError("Select an active product.")
            previous = product["quantity"]
            updated = previous + amount if kind == "IN" else previous - amount
            if updated < 0:
                raise InventoryError(f"Insufficient stock. Available units: {previous}.")
            if updated > 1_000_000_000:
                raise InventoryError("The resulting stock exceeds the supported limit.")
            conn.execute("UPDATE products SET quantity=? WHERE id=?", (updated, product_id))
            conn.execute("""INSERT INTO transactions
                (product_id,sku,product_name,kind,amount,previous,updated,user_id,supplier_id,notes)
                VALUES(?,?,?,?,?,?,?,?,?,?)""", (product_id, product["sku"], product["name"],
                kind, amount, previous, updated, session.id, supplier_id, notes))
        return updated
