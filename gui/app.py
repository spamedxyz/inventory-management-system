import logging
from tkinter import messagebox

import customtkinter as ctk

from database.connection import InventoryError
from gui.catalog_screen import show_catalog
from gui.components import BG, FONT, MUTED, NAV, WHITE, Form, label, setup_tables
from gui.dashboard import show_dashboard
from gui.login import show_login, show_password_required
from gui.reports_screen import show_reports
from gui.stock_screen import show_stock
from modules.authentication import Auth
from modules.catalog import Catalog
from modules.reports import Reports
from modules.stock_management import Stock

PAGES = {
    "Dashboard": "Inventory overview and reorder alerts",
    "Products": "Browse stock levels and manage the product catalog",
    "Categories": "Organize products by category",
    "Suppliers": "Browse supplier contact information",
    "Stock In": "Receive units into inventory",
    "Stock Out": "Issue units from inventory",
    "History": "Search the permanent stock movement ledger",
    "Reports": "Preview and export inventory and movement data",
}


class InventoryApp(ctk.CTk):
    def __init__(self, db):
        ctk.set_appearance_mode("light")
        super().__init__(fg_color=BG)
        self.title("Inventory Management System")
        self.geometry(f"{min(1230, self.winfo_screenwidth() - 45)}x"
                      f"{min(790, self.winfo_screenheight() - 95)}")
        self.minsize(900, 610)
        setup_tables(self)
        self.auth = Auth(db)
        self.catalog = Catalog(db, self.auth)
        self.stock = Stock(db, self.auth)
        self.reports = Reports(db, self.auth)
        self.session = None
        self.status_label = None
        self.logout()

    def guard(self, action, parent=None):
        try:
            return action()
        except InventoryError as error:
            messagebox.showwarning("Inventory", str(error), parent=parent or self)
        except OSError:
            logging.exception("File operation failed")
            messagebox.showerror("File error", "Check the destination and file permissions.",
                                 parent=parent or self)
        except Exception:
            logging.exception("Unexpected application error")
            messagebox.showerror("Application error", "The operation failed. See the application log.",
                                 parent=parent or self)

    def report_callback_exception(self, kind, error, traceback):
        logging.error("GUI callback failed", exc_info=(kind, error, traceback))
        messagebox.showerror("Application error", "The operation failed. See the application log.",
                             parent=self)

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.status_label = None

    def logout(self, notice=""):
        self.auth.logout(self.session)
        self.session = None
        self.clear()
        show_login(self, notice)

    def status(self, value):
        if self.status_label is not None:
            self.status_label.configure(text=value)

    def nav_button(self, parent, text, action):
        return ctk.CTkButton(parent, text=text, command=action, anchor="w", height=34,
                             font=(FONT, 13), fg_color="transparent",
                             hover_color="#28416B", text_color=WHITE)

    def show_workspace(self):
        self.clear()
        self.sidebar = ctk.CTkFrame(self, width=185, fg_color=NAV, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        label(self.sidebar, "Inventory", 23, WHITE, True).pack(anchor="w", padx=17, pady=(17, 0))
        label(self.sidebar, "Stock management", 12, "#BBCDEE").pack(anchor="w", padx=17, pady=(0, 12))
        self.nav_button(self.sidebar, "Sign out", self.logout).pack(side="bottom", fill="x", padx=10, pady=9)
        role = "Administrator" if self.session.role == "admin" else "Employee"
        label(self.sidebar, f"{self.session.username}\n{role}", 12, "#BBCDEE",
              justify="left", wraplength=145).pack(side="bottom", anchor="w", padx=17, pady=2)
        area = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        area.pack(side="left", fill="both", expand=True, padx=20, pady=(16, 9))
        self.content = ctk.CTkFrame(area, fg_color="transparent")
        self.content.pack(fill="both", expand=True)
        self.status_label = label(area, "", 12, MUTED)
        self.status_label.pack(side="bottom", anchor="w", pady=(4, 0))
        self.navigation = {}
        if self.session.must_change:
            show_password_required(self, self.content)
            return
        for page in PAGES:
            widget = self.nav_button(self.sidebar, page, lambda p=page: self.guard(lambda: self.navigate(p)))
            widget.pack(fill="x", padx=10, pady=1)
            self.navigation[page] = widget
        self.nav_button(self.sidebar, "Change password", self.change_password).pack(
            side="bottom", fill="x", padx=10, pady=2)
        if self.session.role == "admin":
            self.nav_button(self.sidebar, "Add user", self.new_user).pack(fill="x", padx=10, pady=1)
        self.navigate("Dashboard")

    def navigate(self, page):
        for widget in self.content.winfo_children():
            widget.destroy()
        for name, widget in self.navigation.items():
            widget.configure(fg_color="#28416B" if name == page else "transparent")
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))
        label(header, page, 29, bold=True).pack(anchor="w")
        label(header, PAGES[page], 13, MUTED).pack(anchor="w")
        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.pack(fill="both", expand=True)
        self.status("")
        if page == "Dashboard":
            show_dashboard(self, body)
        elif page in ("Products", "Categories", "Suppliers"):
            show_catalog(self, body, page)
        elif page in ("Stock In", "Stock Out"):
            show_stock(self, body, "IN" if page == "Stock In" else "OUT")
        else:
            show_reports(self, body, history=page == "History")

    def change_password(self):
        fields = [("current_password", "Current password", "", None),
                  ("new_password", "New password", "", None),
                  ("confirm_password", "Confirm new password", "", None)]

        def save(current_password, new_password, confirm_password):
            if new_password != confirm_password:
                raise InventoryError("The new passwords do not match.")
            self.auth.change_password(self.session, current_password, new_password)

        Form(self, "Change password", fields, save,
             on_saved=lambda: self.logout("Password updated. Sign in again."))

    def new_user(self):
        fields = [("username", "Username", "", None),
                  ("password", "Temporary password", "", None),
                  ("role", "Role", "Employee", {"Employee": "employee", "Administrator": "admin"})]
        Form(self, "Add user", fields, lambda **v: self.auth.create_user(self.session, **v),
             on_saved=lambda: self.status("User created. They must change their password at sign-in."))
