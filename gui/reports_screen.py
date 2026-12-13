from pathlib import Path
import tkinter.filedialog as dialogs
import customtkinter as ctk

from gui.components import Table, button, choice, entry, label
from modules.reports import HISTORY_HEADERS, REPORTS, export_csv


def show_reports(app, parent, history=False):
    first = ctk.CTkFrame(parent, fg_color="transparent")
    first.pack(fill="x", pady=(0, 7))
    second = ctk.CTkFrame(parent, fg_color="transparent")
    second.pack(fill="x", pady=(0, 12))
    types = ("All movements", "Stock in", "Stock out") if history else REPORTS
    selector = choice(first, types, command=lambda _: update_date_controls())
    selector.pack(side="left", padx=(0, 8))
    search = entry(first, placeholder="Search SKU, product or user", width=230)
    if history:
        search.pack(side="left")
    for caption in ("From", "Through"):
        label(second, caption, 13).pack(side="left", padx=(0, 5))
        field = entry(second, placeholder="YYYY-MM-DD", width=126)
        field.pack(side="left", padx=(0, 10))
        if caption == "From":
            start = field
        else:
            end = field
    result = ctk.CTkFrame(parent, fg_color="transparent")
    result.pack(fill="both", expand=True)
    preview = None

    def update_date_controls():
        active = history or selector.get() in ("Stock in", "Stock out")
        for field in (start, end):
            field.configure(state="normal" if active else "disabled")

    def fetch():
        name = selector.get()
        if history:
            kind = {"Stock in": "IN", "Stock out": "OUT"}.get(name)
            return HISTORY_HEADERS, app.reports.history(app.session, kind, start.get().strip(),
                                                       end.get().strip(), search.get().strip())
        return REPORTS[name], app.reports.generate(app.session, name, start.get().strip(), end.get().strip())

    def refresh():
        nonlocal preview
        headers, rows = fetch()
        if preview is not None:
            preview.destroy()
        preview = Table(result, headers)
        preview.pack(fill="both", expand=True)
        preview.populate(rows)
        app.status(f"{len(rows):,} records")

    def export():
        headers, rows = fetch()
        name = selector.get().lower().replace(" ", "-") + ".csv"
        path = dialogs.asksaveasfilename(parent=app, initialfile=name, defaultextension=".csv",
                                        initialdir=Path(__file__).resolve().parents[1] / "exports",
                                        filetypes=[("CSV files", "*.csv")])
        if path:
            export_csv(path, headers, rows)
            app.status(f"Exported {len(rows):,} records.")

    button(second, "Apply filters" if history else "Preview", lambda: app.guard(refresh),
           width=100).pack(side="left", padx=(0, 8))
    button(second, "Export CSV", lambda: app.guard(export), secondary=True, width=105).pack(side="left")
    for field in (search, start, end):
        field.bind("<Return>", lambda _: app.guard(refresh))
    update_date_controls()
    refresh()
