from pathlib import Path

from modules.authentication import DEFAULT_PASSWORD, hash_password


def initialize(db):
    db.path.parent.mkdir(parents=True, exist_ok=True)
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with db.connect() as conn:
        # executescript closes the read transaction before starting this explicit write.
        conn.executescript("BEGIN IMMEDIATE;\n" + schema)
    with db.connect() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE username='admin'").fetchone()
    if not exists:
        secret = hash_password(DEFAULT_PASSWORD)
        with db.connect(write=True) as conn:
            conn.execute("INSERT INTO users(username,secret,role,must_change) VALUES('admin',?,'admin',1)"
                         " ON CONFLICT(username) DO NOTHING", (secret,))
