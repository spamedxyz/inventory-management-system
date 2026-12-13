import sys
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

BLUE = "#2458D3"
NAV = "#132444"
INK = "#172642"
MUTED = "#536581"
BG = "#EDF2F8"
LINE = "#DCE5F1"
WHITE = "#FFFFFF"
FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"


def label(parent, text, size=14, color=INK, bold=False, **kwargs):
    return ctk.CTkLabel(parent, text=text, text_color=color,
                        font=(FONT, size, "bold" if bold else "normal"), **kwargs)


def button(parent, text, action, secondary=False, **kwargs):
    return ctk.CTkButton(parent, text=text, command=action, height=36,
                         fg_color="#E6EEFF" if secondary else BLUE,
                         hover_color="#D5E3FF" if secondary else "#1C46AA",
                         text_color=BLUE if secondary else WHITE, **kwargs)


def setup_tables(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", rowheight=32, font=(FONT, 10),
                    background=WHITE, fieldbackground=WHITE, foreground=INK, borderwidth=0, relief="flat")
    style.configure("Treeview.Heading", background="#E8EFF9", foreground=INK,
                    relief="flat", font=(FONT, 10, "bold"), padding=(8, 8))
    for orientation in ("Vertical", "Horizontal"):
        style.configure(f"{orientation}.TScrollbar", arrowsize=11, relief="flat",
                        background="#BFCEE2", troughcolor="#EDF2F8", bordercolor="#EDF2F8",
                        lightcolor="#BFCEE2", darkcolor="#BFCEE2", arrowcolor=MUTED)
    style.map("Treeview", background=[("selected", BLUE)], foreground=[("selected", WHITE)])


TITLES = {"id": "ID", "sku": "SKU", "kind": "Movement", "amount": "Units",
          "purchase": "Cost (PKR)", "selling": "Price (PKR)", "created": "Date / time",
          "minimum": "Reorder level", "quantity": "On hand", "updated": "After",
          "previous": "Before", "user": "Recorded by"}


class Table(ctk.CTkFrame):
    def __init__(self, parent, headers, height=10):
        super().__init__(parent, fg_color=WHITE, corner_radius=0)
        self.headers = headers
        self.tree = ttk.Treeview(self, columns=headers, show="headings", height=height,
                                 selectmode="browse")
        for key in headers:
            self.tree.heading(key, text=TITLES.get(key, key.title()), anchor="w")
            width = 72 if key in ("id", "amount", "previous", "updated", "quantity") else 125
            if key in ("name", "product", "created", "notes", "description", "address", "email"):
                width = 175
            self.tree.column(key, minwidth=55, width=width, anchor="w", stretch=True)
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.tree.tag_configure("alternate", background="#F5F8FC")
        self.records = {}

    def populate(self, rows):
        from modules.reports import cell

        self.tree.delete(*self.tree.get_children())
        self.records = {str(row["id"]): row for row in rows}
        for index, (row_id, row) in enumerate(self.records.items()):
            self.tree.insert("", "end", iid=row_id, values=[cell(row, key) for key in self.headers],
                             tags=("alternate",) if index % 2 else ())

    def selected(self):
        selection = self.tree.selection()
        return self.records[selection[0]] if selection else None


def entry(parent, placeholder="", initial="", secret=False, width=200):
    widget = ctk.CTkEntry(parent, height=36, width=width, border_color=LINE,
                          fg_color=WHITE, text_color=INK, placeholder_text=placeholder,
                          show="*" if secret else "")
    if initial != "":
        widget.insert(0, str(initial))
    return widget


def choice(parent, choices, initial=None, width=190, command=None):
    values = list(choices)
    variable = tk.StringVar(parent, value=initial if initial in values else values[0])
    widget = ctk.CTkOptionMenu(parent, values=values, variable=variable, height=36,
                               width=width, fg_color="#E6EEFF", button_color="#D3E0FC",
                               button_hover_color="#C0D2F9", text_color=INK, command=command,
                               dynamic_resizing=False)
    return widget


class Form(ctk.CTkToplevel):
    def __init__(self, app, title, fields, submit, action_text="Save", on_saved=None):
        super().__init__(app)
        self.title(title)
        self.geometry(f"520x{min(690, 153 + 57 * len(fields))}")
        self.minsize(450, 300)
        self.transient(app)
        self.configure(fg_color=BG)
        label(self, title, 24, bold=True).pack(anchor="w", padx=22, pady=(14, 4))
        body = ctk.CTkScrollableFrame(self, fg_color=WHITE)
        body.pack(fill="both", expand=True, padx=20, pady=(4, 8))
        body.grid_columnconfigure(1, weight=1)
        widgets = {}
        for index, (key, caption, initial, options) in enumerate(fields):
            label(body, caption, 13).grid(row=index, column=0, sticky="w", padx=8, pady=8)
            if options:
                widget = choice(body, options, initial, width=230)
                getter = lambda w=widget, o=options: o[w.get()]
            else:
                widget = entry(body, initial=initial, secret="password" in key)
                getter = widget.get
            widget.grid(row=index, column=1, sticky="ew", padx=(4, 8), pady=8)
            widgets[key] = getter

        def save():
            def execute():
                submit(**{key: getter() for key, getter in widgets.items()})
                self.destroy()
                if on_saved:
                    on_saved()

            app.guard(execute, parent=self)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=20, pady=(0, 12))
        button(footer, action_text, save).pack(side="right")
        button(footer, "Cancel", self.destroy, secondary=True).pack(side="right", padx=8)
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Return>", lambda _: save())
        self.update_idletasks()
        self.grab_set()
        self.focus_set()
