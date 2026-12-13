import customtkinter as ctk

from gui.components import BLUE, LINE, MUTED, WHITE, Table, label
from modules.validation import money


def show_dashboard(app, parent):
    metrics, low, recent = app.reports.dashboard(app.session)
    captions = ("Total products", "Categories", "Suppliers", "Stock units", "Inventory at cost",
                "Low-stock products")
    values = [f"{v:,}" for v in metrics]
    values[4] = "PKR " + money(metrics[4])
    grid = ctk.CTkFrame(parent, fg_color="transparent")
    grid.pack(fill="x")
    for column in range(3):
        grid.grid_columnconfigure(column, weight=1, uniform="cards")
    for index, (caption, value) in enumerate(zip(captions, values)):
        card = ctk.CTkFrame(grid, fg_color=WHITE, border_width=1, border_color=LINE, corner_radius=12)
        card.grid(row=index // 3, column=index % 3, sticky="nsew", padx=4, pady=4)
        label(card, caption, 13, MUTED).pack(anchor="w", padx=14, pady=(8, 0))
        value_color = "#995310" if index == 5 and metrics[5] else BLUE
        label(card, value, 22 if index == 4 else 25, value_color, True).pack(
            anchor="w", padx=14, pady=(0, 8))

    label(parent, "Low-stock alerts", 17, bold=True).pack(anchor="w", pady=(12, 2))
    if low:
        table = Table(parent, ("sku", "name", "quantity", "minimum"), height=3)
        table.pack(fill="both", expand=True)
        table.populate(low)
    else:
        label(parent, "No products are at or below their reorder level.", 13, MUTED).pack(anchor="w")
    label(parent, "Recent movements", 17, bold=True).pack(anchor="w", pady=(10, 2))
    table = Table(parent, ("id", "product", "kind", "amount", "updated", "user", "created"), height=4)
    table.pack(fill="both", expand=True)
    table.populate(recent)
