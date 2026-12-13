import customtkinter as ctk

from database.connection import InventoryError
from gui.components import BG, MUTED, NAV, WHITE, button, entry, label


def show_login(app, notice=""):
    panel = ctk.CTkFrame(app, fg_color=BG, corner_radius=0)
    panel.pack(fill="both", expand=True)
    left = ctk.CTkFrame(panel, fg_color=NAV, corner_radius=0, width=360)
    left.pack(side="left", fill="y")
    left.pack_propagate(False)
    intro = ctk.CTkFrame(left, fg_color="transparent")
    intro.place(relx=0.12, rely=0.43, anchor="w")
    label(intro, "Inventory\nManagement", 36, WHITE, True, justify="left").pack(anchor="w")
    label(intro, "Air University · Kamra\nCSE325 · Fall 2026", 15, "#BBCDEE",
          justify="left").pack(anchor="w", pady=(18, 0))
    right = ctk.CTkFrame(panel, fg_color="transparent")
    right.pack(side="left", fill="both", expand=True)
    card = ctk.CTkFrame(right, fg_color=WHITE, corner_radius=20, border_width=1,
                        border_color="#DCE5F1")
    card.place(relx=0.5, rely=0.5, anchor="center")
    label(card, "Sign in", 28, bold=True).pack(anchor="w", padx=30, pady=(22, 4))
    label(card, notice or "Enter your inventory account details.", 13, MUTED).pack(
        anchor="w", padx=30, pady=(0, 12))
    label(card, "Username", 13, bold=True).pack(anchor="w", padx=30)
    username = entry(card, width=290)
    username.pack(padx=30, pady=(2, 9))
    label(card, "Password", 13, bold=True).pack(anchor="w", padx=30)
    password = entry(card, width=290, secret=True)
    password.pack(padx=30, pady=(2, 16))

    def submit():
        def sign_in():
            app.session = app.auth.login(username.get(), password.get())
            app.show_workspace()
        app.guard(sign_in)

    button(card, "Sign in", submit, width=290).pack(padx=30, pady=(0, 24))
    for widget in (username, password):
        widget.bind("<Return>", lambda _: submit())
    username.focus_set()


def show_password_required(app, parent):
    label(parent, "Change your temporary password", 28, bold=True).pack(anchor="w", pady=(5, 8))
    label(parent, "Set a new password before opening the inventory workspace.", 14, MUTED).pack(
        anchor="w", pady=(0, 18))
    fields = []
    for caption in ("Temporary password", "New password", "Confirm new password"):
        label(parent, caption, 13, bold=True).pack(anchor="w")
        widget = entry(parent, secret=True, width=330)
        widget.pack(anchor="w", pady=(3, 10))
        fields.append(widget)

    def submit():
        def change():
            current, new, confirmation = [widget.get() for widget in fields]
            if new != confirmation:
                raise InventoryError("The new passwords do not match.")
            app.auth.change_password(app.session, current, new)
            app.logout("Password updated. Sign in again.")
        app.guard(change)

    button(parent, "Change password", submit, width=170).pack(anchor="w", pady=8)
    for widget in fields:
        widget.bind("<Return>", lambda _: submit())
