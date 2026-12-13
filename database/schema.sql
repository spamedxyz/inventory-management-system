CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT NOT NULL COLLATE NOCASE UNIQUE,
 secret TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','employee')),
 must_change INTEGER NOT NULL CHECK(must_change IN (0,1))
);
CREATE TABLE IF NOT EXISTS categories (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(trim(name)) > 0)
);
CREATE TABLE IF NOT EXISTS suppliers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL CHECK(length(trim(name)) > 0),
 contact TEXT NOT NULL, phone TEXT NOT NULL, email TEXT NOT NULL, address TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, sku TEXT NOT NULL COLLATE NOCASE UNIQUE,
 name TEXT NOT NULL CHECK(length(trim(name)) > 0), category_id INTEGER NOT NULL REFERENCES categories(id),
 description TEXT NOT NULL, purchase INTEGER NOT NULL CHECK(typeof(purchase)='integer' AND purchase>=0),
 selling INTEGER NOT NULL CHECK(typeof(selling)='integer' AND selling>=0),
 quantity INTEGER NOT NULL DEFAULT 0 CHECK(typeof(quantity)='integer' AND quantity BETWEEN 0 AND 1000000000),
 minimum INTEGER NOT NULL CHECK(typeof(minimum)='integer' AND minimum BETWEEN 0 AND 1000000000),
 created TEXT NOT NULL DEFAULT (datetime('now','localtime')),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1) AND (archived=0 OR quantity=0))
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
 sku TEXT NOT NULL, product_name TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('IN','OUT')),
 amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount>0),
 previous INTEGER NOT NULL CHECK(previous>=0), updated INTEGER NOT NULL CHECK(updated>=0),
 user_id INTEGER NOT NULL REFERENCES users(id), supplier_id INTEGER REFERENCES suppliers(id),
 notes TEXT NOT NULL, created TEXT NOT NULL DEFAULT (datetime('now','localtime')),
 CHECK(updated=previous+CASE kind WHEN 'IN' THEN amount ELSE -amount END),
 CHECK(kind='IN' OR supplier_id IS NULL)
);
CREATE INDEX IF NOT EXISTS product_category ON products(category_id);
CREATE INDEX IF NOT EXISTS transaction_product ON transactions(product_id);
CREATE INDEX IF NOT EXISTS transaction_supplier ON transactions(supplier_id);
CREATE INDEX IF NOT EXISTS transaction_kind_date ON transactions(kind,created);
CREATE TRIGGER IF NOT EXISTS permanent_update BEFORE UPDATE ON transactions
BEGIN SELECT RAISE(ABORT,'Transaction history is permanent'); END;
CREATE TRIGGER IF NOT EXISTS permanent_delete BEFORE DELETE ON transactions
BEGIN SELECT RAISE(ABORT,'Transaction history is permanent'); END;
