# Inventory Management System

**CSE325 · Software Construction and Development**  
Air University, Aerospace & Aviation Campus Kamra  
Instructor Mr. Danish Munir · Fall 2026

A desktop inventory system built with Python, CustomTkinter and SQLite. The dashboard tracks available stock, estimated inventory value at purchase cost, reorder alerts and recent activity. Prices and reports use PKR. The application runs offline after setup.

## Windows installation

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/). Keep the Tcl/Tk and IDLE component selected. Windows 10 or 11 at 1366 × 768 or larger is recommended.
2. Extract the entire ZIP to a writable folder. Open the extracted **InventoryManagementSystem** folder and double-click **setup.bat** once. The first setup needs internet access to install the packages.
3. Double-click **run.bat** to start the app. For a new database, sign in as **admin** with **AdminSetup!2026**.
4. Enter the temporary password, set and confirm a new password of at least 10 characters, then sign in again.

## Daily use

| Task | How it works |
| --- | --- |
| Set up inventory | Create a category, add suppliers as needed, then add products. An optional opening quantity creates a stock-in ledger entry. |
| Receive or issue units | Pick a product in Stock In or Stock Out, enter whole units, and save. Stock In accepts an optional supplier. |
| Find a record | Search products by SKU or name and filter by category. Search suppliers by name, contact, phone or email. History supports movement, date and text filters. |
| Review alerts | The dashboard flags stock at or below its reorder level. Inventory value is purchase price multiplied by current units, summed over active products. |
| Export reports | Choose a report, apply optional dates for movement reports, and select **Export CSV**. Dates use YYYY-MM-DD and include both endpoint days. CSV exports use UTF-8 with a BOM for Excel. |
| Add accounts | Administrators use **Add user** to create an employee or administrator. Each new account changes its temporary password at first sign-in. |

Administrators manage catalog records and create accounts. Employees can view inventory, receive and issue stock, search history, and export reports. Signed-in users can change their own passwords. Sessions live in memory and are cleared on sign-out or app exit. The default database starts with only the setup administrator.

Products can be removed when their stock reaches zero. Products with movements are archived so their ledger remains accessible. Their SKUs stay reserved. Categories and suppliers that are still referenced cannot be removed. The history shows the product name and SKU recorded at the time of the movement and the current supplier name.

## Database and backups

The default Windows database is `%LOCALAPPDATA%\KamraInventory\inventory.sqlite3`. The rotating diagnostic log is `inventory.log` in the same folder. A launch initializes missing tables and keeps existing data. To back up data, close every instance using the database and copy the database file. To open a separate local database, use `run.bat --database "C:\path\inventory.sqlite3"`.

SQLite is an embedded database intended for a local disk. Keep the file in a writable Windows user folder. The file is readable by users with operating-system access to it, so keep the database, backups and exported reports in an appropriately restricted folder. Prices are stored as integer paisa to avoid floating-point rounding. The app uses local machine dates and time.

### Optional sample data

From Command Prompt in the project folder, run:

```bat
.venv\Scripts\python.exe seed_demo.py
run.bat --database demo_data\sample.sqlite3
```

The standalone sample uses username `admin` and password `SampleAdmin!2026`. The seed command refuses to overwrite a file. Use `--output` with a new path to create another sample.

## Tests and concurrency demo

From Command Prompt in the project folder:

```bat
.venv\Scripts\activate.bat
python -m pytest -v
python demo_concurrency.py
```

Pytest uses temporary files. The independent demo creates its own temporary database and launches both employees in separate threads with independent connections. Both requests are released together. Events make Employee A take the write lock first so the presentation reliably ends at 3 units. The separate unordered race test allows either winner and expects exactly one committed issue.

Every stock write begins an immediate SQLite transaction before reading the balance. The winning writer changes inventory and appends the movement within that transaction. Once the lock is released, the second writer reads the latest balance and rejects an excessive request. A failed movement rolls back both changes. SQLite also enforces foreign keys, unique SKUs, nonnegative stock, ledger arithmetic and permanent history. The connection waits up to five seconds for a busy database and then prompts the operator to retry.

### Release verification

- Python 3.12.16 on Linux, clean virtual environment, all 22 Pytest cases passed. These cover role enforcement, password changes, catalog validation, stock activity, history, rollback, reports, CSV and concurrent issuing.
- The independent demo started with 10 units. Employee A issued 7 units, Employee B's request for 6 was rejected, and one stock-out entry was committed. Final quantity was 3.
- CustomTkinter was exercised on a 1366 × 768 virtual Linux display. The smoke test opened every page and exercised login, password changes, category and product creation, stock in/out, and employee restrictions.
- The Windows batch launchers are included. Native Windows execution and Windows display scaling remain unverified.

## Project layout

| Path | Purpose |
| --- | --- |
| `main.py` | CLI entry point, logging, database initialization and GUI startup |
| `database/` | Connection lifecycle, error mapping, schema and initialization |
| `modules/` | Sessions, catalog, validation, stock movements, history and reports |
| `gui/` | Sidebar, login, dashboard, catalog, stock, history, reports and shared widgets |
| `tests/` | Isolated database tests and threaded stock-out tests |
| `demo_concurrency.py` | Reproducible concurrent stock-out demonstration |
| `seed_demo.py` | Opt-in sample database creation |
| `exports/` | Optional local destination for CSV reports |

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Setup cannot find Python | Install Python 3.11+ with Tcl/Tk, reopen the project and rerun setup. |
| Setup cannot install dependencies | Check the internet connection and read the pip error shown by setup. If the environment is damaged, remove only the project's `.venv` folder and rerun setup. |
| The default password fails | The setup credentials work only before the password change and on the correct database. Sample data uses its own credentials. |
| Database is busy | Wait briefly and try again. Close duplicate instances if they are holding the database open in a transaction. |
| CSV export fails | Choose a writable destination and close any spreadsheet that has the target CSV open. |
| App startup fails | Read the batch window output and check `inventory.log` in the database folder. |

## Git workflow

Create a local repository and commit this baseline from the project folder:

```sh
git init -b main
git add .
git commit -m "Add desktop inventory application and stock integrity tests"
```

Use branches such as `feature/report-filters` and `fix/stock-validation`. Run the tests before opening a pull request. Review and merge changes into `main` after checks pass. Example commits include `Add date filtering to stock movement reports` and `Test rollback after a rejected ledger insert`. The ignore rules exclude local databases, virtual environments, logs and CSV exports.
## Product Management

The Inventory Management System provides product management functionality to help users maintain product records.

### Product Features
- Add new products with SKU, name, category, description, and pricing details.
- Update existing product information.
- Search products by name or SKU.
- Filter products by category.
- Validate product information before saving.
- Maintain opening stock records and transaction history.
- Prevent unauthorized users from modifying product records.

### Product Search
The catalog module supports searching products using their names or SKUs. Users can also filter the displayed products by category.

### Inventory Integrity
Existing product quantities are adjusted through stock-in and stock-out operations rather than directly through product editing. This helps maintain accurate inventory records.