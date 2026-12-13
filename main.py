import argparse
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from database.connection import Database, InventoryError
from database.initialization import initialize


def main():
    default_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    parser = argparse.ArgumentParser(description="Inventory Management System")
    parser.add_argument("--database", type=Path,
                        default=default_dir / "KamraInventory" / "inventory.sqlite3")
    parser.add_argument("--init-only", action="store_true", help="Initialize without opening the GUI")
    args = parser.parse_args()
    db = Database(args.database)
    try:
        db.path.parent.mkdir(parents=True, exist_ok=True)
        logfile = db.path.with_name("inventory.log")
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                            handlers=[RotatingFileHandler(logfile, maxBytes=500_000,
                                                          backupCount=2, encoding="utf-8")])
        initialize(db)
        if args.init_only:
            print(f"Database ready at {db.path.resolve()}")
        else:
            from gui.app import InventoryApp

            InventoryApp(db).mainloop()
    except InventoryError as error:
        logging.exception("Startup failed")
        print(error)
        return 1
    except Exception:
        logging.exception("Startup failed")
        print("Could not start the application. Check inventory.log or the terminal error.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
