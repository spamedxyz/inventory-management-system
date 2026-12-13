import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class InventoryError(Exception):
    """An error that can be shown directly to the operator."""


class Database:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self, write=False):
        connection = None
        try:
            connection = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            connection.commit()
        except sqlite3.Error as error:
            if connection is not None:
                connection.rollback()
            logging.getLogger(__name__).warning("SQLite operation failed", exc_info=True)
            code = getattr(error, "sqlite_errorcode", 0) & 255
            if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                message = "The database is busy. Try the operation again."
            elif "products.sku" in str(error):
                message = "That SKU already exists, including archived products."
            elif "categories.name" in str(error):
                message = "That category name already exists."
            elif "users.username" in str(error):
                message = "That username already exists."
            elif code == sqlite3.SQLITE_CONSTRAINT:
                message = "The record is in use or the change violates a database rule."
            else:
                message = "The database operation failed. Check the application log."
            raise InventoryError(message) from error
        except BaseException:
            if connection is not None:
                connection.rollback()
            raise
        finally:
            if connection is not None:
                connection.close()
