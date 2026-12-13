import customtkinter as ctk

from gui.components import MUTED, WHITE, button, choice, entry, label


def show_stock(app, parent, kind):
    session = app.session
    products = app.catalog.products(session)
    if not products:
        label(parent, "Add a product before recording stock movements.", 15, MUTED).pack(anchor="w")
        return
    card = ctk.CTkFrame(parent, fg_color=WHITE, corner_radius=14)
    card.pack(fill="x", pady=(0, 12))
    card.grid_columnconfigure(1, weight=1)
    choices = {f"{p['sku']}   |   {p['name']}   (#{p['id']})": p for p in products}
    available = label(card, "", 13, MUTED)

    def update_available(selection):
        row = choices[selection]
        available.configure(text=f"{row['quantity']:,} units on hand  ·  Reorder level {row['minimum']:,}")

    selected = choice(card, choices, width=440, command=update_available)
    label(card, "Product", bold=True).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 0))
    selected.grid(row=0, column=1, sticky="ew", padx=18, pady=(16, 0))
    available.grid(row=1, column=1, sticky="w", padx=18, pady=(4, 8))
    update_available(selected.get())
    quantity = entry(card, placeholder="Whole units")
    label(card, "Quantity", bold=True).grid(row=2, column=0, sticky="w", padx=18, pady=8)
    quantity.grid(row=2, column=1, sticky="ew", padx=18, pady=8)
    supplier = None
    suppliers = {"No supplier": None}
    if kind == "IN":
        suppliers.update({f"{s['name']}  ·  #{s['id']}": s["id"]
                          for s in app.catalog.suppliers(session)})
        supplier = choice(card, suppliers)
        label(card, "Supplier", bold=True).grid(row=3, column=0, sticky="w", padx=18, pady=8)
        supplier.grid(row=3, column=1, sticky="ew", padx=18, pady=8)
    notes = entry(card, placeholder="Optional reference or reason")
    label(card, "Notes", bold=True).grid(row=4, column=0, sticky="w", padx=18, pady=8)
    notes.grid(row=4, column=1, sticky="ew", padx=18, pady=8)

    def save():
        def execute():
            product = choices[selected.get()]
            supplier_id = suppliers[supplier.get()] if supplier is not None else None
            stock = app.stock.move(session, product["id"], kind, quantity.get(), supplier_id, notes.get())
            app.navigate("Stock In" if kind == "IN" else "Stock Out")
            app.status(f"Movement recorded. {stock:,} units now on hand.")
        app.guard(execute)

    button(card, "Receive stock" if kind == "IN" else "Issue stock", save, width=160).grid(
        row=5, column=1, sticky="w", padx=18, pady=(10, 18))
    quantity.bind("<Return>", lambda _: save())
