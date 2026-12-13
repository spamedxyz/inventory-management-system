import customtkinter as ctk
from tkinter import messagebox

from database.connection import InventoryError
from gui.components import Form, Table, button, choice, entry
from modules.reports import PRODUCT_HEADERS, REPORTS, cell

HEADERS = {"Products": tuple(key for key in PRODUCT_HEADERS if key != "description"),
           "Categories": ("id", "name"), "Suppliers": REPORTS["Suppliers"]}
FIELDS = {
    "Products": (
        ("sku", "SKU", ""), ("name", "Product name", ""),
        ("category_id", "Category", ""), ("description", "Description", ""),
        ("purchase", "Purchase price (PKR)", "0.00"), ("selling", "Selling price (PKR)", "0.00"),
        ("minimum", "Minimum stock level", "0"),
    ),
    "Categories": (("name", "Category name", ""),),
    "Suppliers": (("name", "Supplier name", ""), ("contact", "Contact person", ""),
                  ("phone", "Phone number", ""), ("email", "Email", ""), ("address", "Address", "")),
}


def show_catalog(app, parent, entity):
    catalog = app.catalog
    session = app.session
    admin = session.role == "admin"
    toolbar = ctk.CTkFrame(parent, fg_color="transparent")
    toolbar.pack(fill="x", pady=(0, 10))
    search = entry(toolbar, placeholder="Search inventory" if entity == "Products" else "Search suppliers")
    category = None
    categories = {}
    if entity != "Categories":
        search.pack(side="left", padx=(0, 8))
    if entity == "Products":
        categories = {f"{c['name']}  ·  #{c['id']}": c["id"] for c in catalog.categories(session)}
        category = choice(toolbar, {"All categories": None, **categories}, width=160,
                          command=lambda _: app.guard(refresh))
        category.pack(side="left", padx=(0, 8))
    actions = ctk.CTkFrame(parent, fg_color="transparent")
    actions.pack(fill="x", pady=(0, 10))
    table = Table(parent, HEADERS[entity])
    table.pack(fill="both", expand=True)

    def refresh():
        if entity == "Products":
            rows = catalog.products(session, search.get().strip(), categories.get(category.get()))
        elif entity == "Suppliers":
            rows = catalog.suppliers(session, search.get().strip())
        else:
            rows = catalog.categories(session)
        table.populate(rows)
        app.status(f"{len(rows):,} records")

    search.bind("<Return>", lambda _: app.guard(refresh))
    if entity != "Categories":
        button(toolbar, "Search", lambda: app.guard(refresh), secondary=True, width=72).pack(side="left")

    def selected():
        row = table.selected()
        if row is None:
            raise InventoryError("Select a row first.")
        return row

    def details():
        row = selected()
        from gui.components import TITLES
        keys = PRODUCT_HEADERS if entity == "Products" else HEADERS[entity]
        lines = [f"{TITLES.get(key, key.title())}: {cell(row, key)}" for key in keys]
        messagebox.showinfo("Record details", "\n".join(lines), parent=app)

    def edit(existing=False):
        row = selected() if existing else None
        if entity == "Products" and not categories:
            raise InventoryError("Create a category before adding a product.")
        fields = []
        for key, caption, default in FIELDS[entity]:
            if key == "category_id":
                initial = next((label for label, value in categories.items()
                                if row is not None and row["category_id"] == value), "")
                fields.append((key, caption, initial, categories))
            else:
                fields.append((key, caption, cell(row, key) if row is not None else default, None))
        if entity == "Products" and row is None:
            fields.append(("opening", "Opening stock", "0", None))
        save = {"Products": catalog.save_product, "Categories": catalog.save_category,
                "Suppliers": catalog.save_supplier}[entity]

        def submit(**values):
            save(session, record=row["id"] if row is not None else None, **values)

        def saved():
            refresh()
            app.status("Record saved.")

        Form(app, "Edit record" if existing else "Add record", fields, submit, on_saved=saved)

    def remove():
        row = selected()
        if messagebox.askyesno("Remove record", f"Remove {row['name']} from {entity.lower()}?",
                               icon="warning", parent=app):
            catalog.delete(session, entity, row["id"])
            refresh()
            app.status("Record removed.")

    if admin:
        button(actions, "Add", lambda: app.guard(edit), width=92).pack(side="left", padx=(0, 8))
        button(actions, "Edit", lambda: app.guard(lambda: edit(True)), secondary=True, width=85).pack(
            side="left", padx=(0, 8))
        button(actions, "Remove", lambda: app.guard(remove), secondary=True, width=85).pack(
            side="left", padx=(0, 8))
    button(actions, "View details", lambda: app.guard(details), secondary=True, width=98).pack(side="left")
    table.tree.bind("<Double-1>", lambda _: app.guard(details))
    refresh()
