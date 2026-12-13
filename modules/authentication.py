import hashlib
import hmac
import secrets
from dataclasses import dataclass
from threading import RLock

from database.connection import InventoryError

DEFAULT_PASSWORD = "AdminSetup!2026"
ITERATIONS = 600_000


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password, secret):
    salt, digest = secret.split(":")
    result = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return hmac.compare_digest(result, bytes.fromhex(digest))


@dataclass(frozen=True)
class Session:
    id: int
    username: str
    role: str
    must_change: bool
    token: str


class Auth:
    def __init__(self, db):
        self.db = db
        self.sessions = {}
        self.lock = RLock()

    def login(self, username, password):
        with self.db.connect() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
        if not user or not verify_password(password, user["secret"]):
            raise InventoryError("Invalid username or password.")
        session = Session(user["id"], user["username"], user["role"], bool(user["must_change"]),
                          secrets.token_urlsafe(24))
        with self.lock:
            self.sessions[session.token] = session
        return session

    def logout(self, session):
        if session:
            with self.lock:
                self.sessions.pop(session.token, None)

    def require(self, session, admin=False, allow_change=False):
        with self.lock:
            valid = session and self.sessions.get(session.token) is session
        if not valid:
            raise InventoryError("Sign in to continue.")
        if session.must_change and not allow_change:
            raise InventoryError("Change your temporary password first.")
        if admin and session.role != "admin":
            raise InventoryError("Administrator permission is required.")

    @staticmethod
    def validate_password(password):
        if not 10 <= len(password) <= 128 or not password.strip() or password == DEFAULT_PASSWORD:
            raise InventoryError("Use a new password of 10–128 characters.")

    def change_password(self, session, current, new):
        self.require(session, allow_change=True)
        self.validate_password(new)
        if current == new:
            raise InventoryError("Choose a different password.")
        with self.db.connect() as conn:
            old = conn.execute("SELECT secret FROM users WHERE id=?", (session.id,)).fetchone()[0]
        if not verify_password(current, old):
            raise InventoryError("Current password is incorrect.")
        secret = hash_password(new)
        with self.db.connect(write=True) as conn:
            result = conn.execute("UPDATE users SET secret=?,must_change=0 WHERE id=? AND secret=?",
                                  (secret, session.id, old))
            if result.rowcount != 1:
                raise InventoryError("The password changed. Sign in again.")
        with self.lock:
            for token, active in list(self.sessions.items()):
                if active.id == session.id:
                    del self.sessions[token]

    def create_user(self, session, username, password, role="employee"):
        self.require(session, admin=True)
        username = username.strip()
        if not 1 <= len(username) <= 40 or not all(c.isalnum() or c in "._-" for c in username):
            raise InventoryError("Use 1–40 letters, numbers, dots, underscores or hyphens.")
        if role not in ("admin", "employee"):
            raise InventoryError("Select a valid role.")
        self.validate_password(password)
        secret = hash_password(password)
        with self.db.connect(write=True) as conn:
            conn.execute("INSERT INTO users(username,secret,role,must_change) VALUES(?,?,?,1)",
                         (username, secret, role))
