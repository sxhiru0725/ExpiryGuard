
import utils.http_session
import utils.transport
import utils.session
import csv
import hashlib
import os
import shutil
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from datetime import datetime, date

try:
    from tkcalendar import DateEntry
except ImportError:
    DateEntry = None


APP_NAME = "ExpiryGuard Industrial"
DB_FILE = "expiryguard.db"
BACKUP_FOLDER = "backups"

CATEGORIES = [
    "Confectionery",
    "Dairy",
    "Crisps",
    "Frozen",
    "Drinks",
    "Bakery",
    "Fruit & Veg",
    "Meat",
    "Ready Meals",
    "Medicine",
    "Household",
    "Other"
]

DISCOUNTS = ["0%", "10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%"]

REMOVE_REASONS = [
    "Expired",
    "Damaged",
    "Sold",
    "Returned",
    "Wasted",
    "Incorrect Entry",
    "Other"
]

# Professional SaaS colour palette
COLOUR_NAVY = "#0F172A"
COLOUR_NAVY_LIGHT = "#1E293B"
COLOUR_BACKGROUND = "#F8FAFC"
COLOUR_SURFACE = "#FFFFFF"
COLOUR_PRIMARY = "#2563EB"
COLOUR_PRIMARY_HOVER = "#1D4ED8"
COLOUR_SUCCESS = "#059669"
COLOUR_WARNING = "#F59E0B"
COLOUR_DANGER = "#EF4444"
COLOUR_TEXT = "#0F172A"
COLOUR_MUTED = "#64748B"


def today_text():
    return date.today().strftime("%Y-%m-%d")


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def format_money(value):
    return f"£{float(value):.2f}"


def parse_date(date_text):
    return datetime.strptime(date_text, "%Y-%m-%d").date()


def days_left(expiry_date):
    return (parse_date(expiry_date) - date.today()).days


def discount_to_number(text):
    try:
        return int(text.replace("%", ""))
    except Exception:
        return 0


def discounted_price(price, discount):
    return float(price) * (1 - int(discount) / 100)


class Database:
    def __init__(self, db_file):
        self.db_file = db_file
        self.conn = sqlite3.connect(db_file)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()
        self.seed_defaults()

    def create_tables(self):
        cur = self.conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode TEXT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                supplier TEXT,
                created_at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS stock_batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                batch_code TEXT,
                quantity INTEGER NOT NULL,
                expiry_date TEXT NOT NULL,
                price REAL NOT NULL,
                discount_percent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS removed_stock (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                barcode TEXT,
                category TEXT,
                supplier TEXT,
                batch_code TEXT,
                quantity INTEGER NOT NULL,
                expiry_date TEXT NOT NULL,
                price REAL NOT NULL,
                discount_percent INTEGER NOT NULL,
                reason TEXT NOT NULL,
                removed_by TEXT NOT NULL,
                removed_at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                role TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        self.conn.commit()

    def seed_defaults(self):
        defaults = {
            "shop_name": "ExpiryGuard Store",
            "expiry_warning_days": "7",
            "low_stock_limit": "5",
            "currency": "£"
        }

        for key, value in defaults.items():
            self.conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value)
            )

        users = [
            ("admin", "admin123", "Admin User", "Admin"),
            ("staff", "staff123", "Staff User", "Staff")
        ]

        for username, password, full_name, role in users:
            self.conn.execute("""
                INSERT OR IGNORE INTO users
                (username, password_hash, full_name, role, active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
            """, (username, hash_password(password), full_name, role, now_text()))

        self.conn.commit()

    def query(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

    def one(self, sql, params=()):
        return self.conn.execute(sql, params).fetchone()

    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def get_setting(self, key):
        row = self.one("SELECT value FROM settings WHERE key = ?", (key,))
        return row["value"] if row else ""

    def set_setting(self, key, value):
        self.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, str(value))
        )

    def add_audit(self, username, role, action, details):
        self.execute("""
            INSERT INTO audit_logs (username, role, action, details, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, role, action, details, now_text()))


class ExpiryGuardApp:
    def __init__(self, root):
        self.root = root
        self.db = Database(DB_FILE)

        self.root.title(APP_NAME)
        self.root.geometry("1550x850")
        self.root.minsize(1200, 680)

        self.current_user = None
        self.current_role = None
        self.current_full_name = None
        self.selected_batch_id = None
        self.selected_product_id = None
        self.user_changed_discount = False

        self.setup_styles()
        self.show_login()

    def setup_styles(self):
        self.root.configure(bg="#F8FAFC")

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            fieldbackground="#FFFFFF",
            rowheight=34,
            font=("Segoe UI", 10),
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background="#F1F5F9",
            foreground="#64748B",
            font=("Segoe UI", 9, "bold"),
            relief="flat"
        )

        style.map(
            "Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", "#2563EB")]
        )

        style.configure(
            "TCombobox",
            fieldbackground="#FFFFFF",
            background="#FFFFFF",
            foreground="#0F172A"
        )

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def button(self, parent, text, command, bg="#0F172A", fg="white"):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=bg,
            activeforeground=fg,
            relief="flat",
            padx=12,
            pady=9,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        )

    def show_login(self):
        self.clear_window()
        self.root.configure(bg="#F8FAFC")

        wrapper = tk.Frame(self.root, bg="#F8FAFC")
        wrapper.pack(fill="both", expand=True)

        # Left professional brand panel
        left_panel = tk.Frame(wrapper, bg="#0F172A", width=560)
        left_panel.pack(side="left", fill="both")
        left_panel.pack_propagate(False)

        accent_line = tk.Frame(left_panel, bg="#2563EB", height=6)
        accent_line.pack(fill="x", side="top")

        tk.Label(
            left_panel,
            text="✦",
            bg="#0F172A",
            fg="#38BDF8",
            font=("Segoe UI", 54, "bold")
        ).pack(anchor="w", padx=62, pady=(72, 0))

        tk.Label(
            left_panel,
            text="Welcome to\nExpiryGuard",
            bg="#0F172A",
            fg="white",
            font=("Segoe UI", 38, "bold"),
            justify="left"
        ).pack(anchor="w", padx=66, pady=(6, 12))

        tk.Label(
            left_panel,
            text="A professional expiry, stock and waste\ncontrol system for small retail businesses.",
            bg="#0F172A",
            fg="#CBD5E1",
            font=("Segoe UI", 14),
            justify="left"
        ).pack(anchor="w", padx=68, pady=(4, 0))

        feature_card = tk.Frame(left_panel, bg="#1E293B", padx=20, pady=18)
        feature_card.pack(anchor="w", padx=68, pady=(42, 0))

        tk.Label(
            feature_card,
            text="✓ Track product batches\n✓ Reduce expired stock losses\n✓ Manage discounts and waste value\n✓ Support admin and staff workflows",
            bg="#1E293B",
            fg="#E2E8F0",
            font=("Segoe UI", 11, "bold"),
            justify="left"
        ).pack(anchor="w")

        tk.Label(
            left_panel,
            text="© 2026 ExpiryGuard. All rights reserved.",
            bg="#0F172A",
            fg="#94A3B8",
            font=("Segoe UI", 9)
        ).pack(side="bottom", anchor="w", padx=68, pady=35)

        # Right login panel
        right_panel = tk.Frame(wrapper, bg="#F8FAFC")
        right_panel.pack(side="right", fill="both", expand=True)

        card_shadow = tk.Frame(right_panel, bg="#E2E8F0")
        card_shadow.place(relx=0.5, rely=0.5, anchor="center", width=430, height=430)

        card = tk.Frame(right_panel, bg="white", padx=46, pady=42)
        card.place(relx=0.5, rely=0.5, anchor="center", width=420, height=420)

        tk.Label(
            card,
            text="ExpiryGuard",
            bg="white",
            fg="#2563EB",
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(0, 28))

        tk.Label(
            card,
            text="Sign in",
            bg="white",
            fg="#0F172A",
            font=("Segoe UI", 27, "bold")
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            card,
            text="Access your dashboard securely.",
            bg="white",
            fg="#64748B",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(0, 24))

        tk.Label(
            card,
            text="Username",
            bg="white",
            fg="#334155",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.login_username = tk.Entry(
            card,
            font=("Segoe UI", 11),
            width=34,
            relief="flat",
            bg="#F1F5F9",
            fg="#0F172A",
            insertbackground="#0F172A"
        )
        self.login_username.pack(ipady=9, pady=(5, 15), fill="x")

        tk.Label(
            card,
            text="Password",
            bg="white",
            fg="#334155",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.login_password = tk.Entry(
            card,
            font=("Segoe UI", 11),
            width=34,
            relief="flat",
            bg="#F1F5F9",
            fg="#0F172A",
            insertbackground="#0F172A",
            show="*"
        )
        self.login_password.pack(ipady=9, pady=(5, 20), fill="x")
        self.login_password.bind("<Return>", lambda event: self.login())

        login_button = tk.Button(
            card,
            text="Log In",
            command=self.login,
            bg="#2563EB",
            fg="white",
            activebackground="#1D4ED8",
            activeforeground="white",
            relief="flat",
            padx=14,
            pady=11,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        )
        login_button.pack(fill="x", pady=(0, 15))

        tk.Label(
            card,
            text="Authorised users only",
            bg="white",
            fg="#94A3B8",
            font=("Segoe UI", 9)
        ).pack(anchor="center")

        tk.Label(
            right_panel,
            text="ExpiryGuard v1.0.0",
            bg="#F8FAFC",
            fg="#94A3B8",
            font=("Segoe UI", 9)
        ).pack(side="bottom", pady=20)

    def login(self):
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()

        user = self.db.one(
            "SELECT * FROM users WHERE username = ? AND active = 1",
            (username,)
        )

        if user and user["password_hash"] == hash_password(password):
            self.current_user = user["username"]
            self.current_role = user["role"]
            self.current_full_name = user["full_name"]

            self.db.add_audit(self.current_user, self.current_role, "LOGIN", "User logged in")
            self.show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password.")

    def logout(self):
        if messagebox.askyesno("Logout", "Do you want to logout?"):
            if self.current_user:
                self.db.add_audit(self.current_user, self.current_role, "LOGOUT", "User logged out")

            self.current_user = None
            self.current_role = None
            self.current_full_name = None
            self.selected_batch_id = None
            self.selected_product_id = None
            self.show_login()

    def show_dashboard(self):
        self.clear_window()
        self.root.configure(bg="#F8FAFC")

        self.create_sidebar()
        self.create_main()

        if DateEntry is None:
            messagebox.showwarning(
                "Calendar Not Installed",
                "Calendar picker is not active because tkcalendar is not installed.\n\n"
                "Run this command:\n\npython -m pip install tkcalendar"
            )

        self.refresh_table()
        self.show_startup_alerts()

    def create_sidebar(self):
        sidebar = tk.Frame(self.root, bg="#0F172A", width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="EXPIRYGUARD", bg="#0F172A", fg="white", font=("Segoe UI", 16, "bold")).pack(pady=(24, 16))

        tk.Label(sidebar, text="👤", bg="white", fg="#0F172A", font=("Segoe UI", 30), width=3).pack(pady=(0, 10))

        tk.Label(sidebar, text=self.current_full_name, bg="#0F172A", fg="white", font=("Segoe UI", 11, "bold")).pack()
        tk.Label(sidebar, text=self.current_role, bg="#0F172A", fg="#E0F2FE", font=("Segoe UI", 9)).pack(pady=(2, 18))

        self.sidebar_button(sidebar, "Dashboard", self.refresh_table)
        self.sidebar_button(sidebar, "Today Checklist", self.show_today_checklist)
        self.sidebar_button(sidebar, "Expiry Report", self.export_expiry_report)
        self.sidebar_button(sidebar, "Removed History", self.show_removed_history)
        self.sidebar_button(sidebar, "Audit Logs", self.show_audit_logs)

        if self.current_role == "Admin":
            self.sidebar_button(sidebar, "Import CSV", self.import_csv)
            self.sidebar_button(sidebar, "Export CSV", self.export_csv)
            self.sidebar_button(sidebar, "Backup Data", self.backup_database)

        if self.current_role == "Admin":
            self.sidebar_button(sidebar, "Settings", self.show_settings)
            self.sidebar_button(sidebar, "Users", self.show_users)

        tk.Frame(sidebar, bg="#0F172A").pack(expand=True, fill="both")
        self.sidebar_button(sidebar, "Logout", self.logout, "#1E293B")

    def sidebar_button(self, parent, text, command, bg="#0F172A"):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="white",
            activebackground="#1E293B",
            activeforeground="white",
            relief="flat",
            anchor="w",
            padx=28,
            pady=10,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        )
        btn.pack(fill="x", pady=1)

    def create_main(self):
        self.main = tk.Frame(self.root, bg="#F8FAFC")
        self.main.pack(side="right", fill="both", expand=True, padx=28, pady=22)

        header = tk.Frame(self.main, bg="#F8FAFC")
        header.pack(fill="x", pady=(0, 15))

        title = "Admin Dashboard" if self.current_role == "Admin" else "Staff Dashboard"

        tk.Label(header, text=title, bg="#F8FAFC", fg="#0F172A", font=("Segoe UI", 26, "bold")).pack(side="left")

        if self.current_role == "Admin":
            self.button(header, "+ Add New Batch", self.clear_inputs, "#2563EB").pack(side="right")

        self.create_dashboard_cards()
        self.create_content_area()

    def create_dashboard_cards(self):
        self.cards = tk.Frame(self.main, bg="#F8FAFC")
        self.cards.pack(fill="x", pady=(0, 12))

        if self.current_role == "Staff":
            self.total_label = self.card("Products To Check", "0", "#0F172A")
            self.expiring_label = self.card("Expiring Soon", "0", "#F59E0B")
            self.expired_label = self.card("Expired", "0", "#EF4444")
            self.low_stock_label = self.card("Low Stock", "0", "#0891B2")
            self.discounted_label = None
            self.stock_value_label = None
            self.waste_label = None
        else:
            self.total_label = self.card("Total Batches", "0", "#0F172A")
            self.expiring_label = self.card("Expiring Soon", "0", "#F59E0B")
            self.expired_label = self.card("Expired", "0", "#EF4444")
            self.low_stock_label = self.card("Low Stock", "0", "#0891B2")
            self.discounted_label = self.card("Discounted", "0", "#7C3AED")
            self.stock_value_label = self.card("Stock Value", "£0.00", "#059669")
            self.waste_label = self.card("Possible Waste", "£0.00", "#7C3AED")

    def card(self, title, value, color):
        card = tk.Frame(self.cards, bg=color, padx=14, pady=9)
        card.pack(side="left", fill="x", expand=True, padx=5)

        tk.Label(card, text=title, bg=color, fg="#EEF2FF", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        label = tk.Label(card, text=value, bg=color, fg="white", font=("Segoe UI", 16, "bold"))
        label.pack(anchor="w", pady=(5, 0))

        return label

    def create_content_area(self):
        content = tk.Frame(self.main, bg="#F8FAFC")
        content.pack(fill="both", expand=True)

        form_outer = tk.Frame(content, bg="white", width=330)
        form_outer.pack(side="left", fill="y", padx=(0, 20))
        form_outer.pack_propagate(False)

        form_canvas = tk.Canvas(
            form_outer,
            bg="white",
            highlightthickness=0,
            width=310
        )
        form_scrollbar = ttk.Scrollbar(
            form_outer,
            orient="vertical",
            command=form_canvas.yview
        )

        self.form = tk.Frame(form_canvas, bg="white", padx=16, pady=14)

        self.form.bind(
            "<Configure>",
            lambda event: form_canvas.configure(scrollregion=form_canvas.bbox("all"))
        )

        form_canvas.create_window((0, 0), window=self.form, anchor="nw", width=310)
        form_canvas.configure(yscrollcommand=form_scrollbar.set)

        form_canvas.pack(side="left", fill="both", expand=True)
        form_scrollbar.pack(side="right", fill="y")

        def scroll_form(event):
            form_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        form_canvas.bind_all("<MouseWheel>", scroll_form)

        tk.Label(self.form, text="Product Batch", bg="white", fg="#0F172A", font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 12))

        top_button_row = tk.Frame(self.form, bg="white")
        top_button_row.pack(fill="x", pady=(0, 8))

        self.save_btn = self.button(top_button_row, "Save", self.save_batch, "#059669")
        self.save_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.remove_btn = self.button(top_button_row, "Remove", self.remove_selected_batch, "#EF4444")
        self.remove_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.button(self.form, "Clear Form", self.clear_inputs, "#475569").pack(fill="x", pady=(0, 10))

        if self.current_role == "Staff":
            self.save_btn.config(state="disabled", bg="#94A3B8")

        self.barcode_entry = self.input_box("Barcode")
        self.name_entry = self.input_box("Product Name")
        self.category_box = self.combo_box("Category", CATEGORIES, "Select Category")
        self.supplier_entry = self.input_box("Supplier")
        self.batch_entry = self.input_box("Batch Code")
        self.quantity_entry = self.input_box("Quantity")
        self.expiry_entry = self.date_box("Expiry Date")
        self.price_entry = self.input_box("Price Per Item")
        self.discount_box = self.combo_box("Discount", DISCOUNTS, "0%")
        self.discount_box.bind("<<ComboboxSelected>>", self.manual_discount_changed)

        self.price_label = tk.Label(self.form, text="Price After Discount: £0.00", bg="white", fg="#16A34A", font=("Segoe UI", 11, "bold"))
        self.price_label.pack(anchor="w", pady=(8, 10))

        self.price_entry.bind("<KeyRelease>", lambda event: self.update_discount_preview())

        if DateEntry is not None:
            self.expiry_entry.bind("<<DateEntrySelected>>", lambda event: self.auto_set_discount())

        tk.Label(
            self.form,
            text="Batch tracking allows the same\nproduct to have different expiry dates.\n\nStaff can remove stock only.\nAdmin can save changes.",
            bg="white",
            fg="#64748B",
            font=("Segoe UI", 9),
            justify="left"
        ).pack(anchor="w", pady=(6, 0))

        table_area = tk.Frame(content, bg="#F8FAFC")
        table_area.pack(side="right", fill="both", expand=True)

        controls = tk.Frame(table_area, bg="#F8FAFC")
        controls.pack(fill="x", pady=(0, 8))

        tk.Label(controls, text="Search", bg="#F8FAFC", fg="#334155", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.search_entry = tk.Entry(controls, bg="white", fg="#0F172A", font=("Segoe UI", 10), relief="flat", width=26)
        self.search_entry.pack(side="left", padx=8, ipady=7)
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh_table())

        tk.Label(controls, text="Filter", bg="#F8FAFC", fg="#334155", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(18, 5))
        self.filter_box = ttk.Combobox(
            controls,
            values=["All", "Expiring Soon", "Expired", "Safe", "Low Stock", "Discounted", "Reorder"],
            state="readonly",
            width=18
        )
        self.filter_box.set("All")
        self.filter_box.pack(side="left", ipady=4)
        self.filter_box.bind("<<ComboboxSelected>>", lambda event: self.refresh_table())

        self.button(controls, "Refresh", self.refresh_table, "#2563EB").pack(side="left", padx=8)

        table_card = tk.Frame(table_area, bg="white", padx=12, pady=12)
        table_card.pack(fill="both", expand=True)

        columns = (
            "Batch ID", "Barcode", "Name", "Category", "Supplier", "Batch",
            "Qty", "Expiry", "Price", "Status", "Discount",
            "Final Price", "Stock", "Reorder", "Waste"
        )

        self.table = ttk.Treeview(table_card, columns=columns, show="headings", height=18)

        widths = {
            "Batch ID": 70,
            "Barcode": 115,
            "Name": 160,
            "Category": 120,
            "Supplier": 120,
            "Batch": 90,
            "Qty": 65,
            "Expiry": 105,
            "Price": 80,
            "Status": 120,
            "Discount": 85,
            "Final Price": 110,
            "Stock": 90,
            "Reorder": 90,
            "Waste": 90
        }

        for col in columns:
            self.table.heading(col, text=col)
            self.table.column(col, width=widths[col], anchor="center")

        self.table.tag_configure("expired", background="#FEE2E2", foreground="#991B1B")
        self.table.tag_configure("soon", background="#FEF3C7", foreground="#92400E")
        self.table.tag_configure("safe", background="#DCFCE7", foreground="#166534")
        self.table.tag_configure("low", background="#DBEAFE", foreground="#1E40AF")

        y = ttk.Scrollbar(table_card, orient="vertical", command=self.table.yview)
        x = ttk.Scrollbar(table_card, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=y.set, xscrollcommand=x.set)

        self.table.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")

        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        self.table.bind("<<TreeviewSelect>>", self.load_selected_batch)

    def input_box(self, label):
        tk.Label(self.form, text=label, bg="white", fg="#334155", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(3, 1))
        entry = tk.Entry(self.form, bg="#F1F5F9", fg="#0F172A", font=("Segoe UI", 10), relief="flat", width=28)
        entry.pack(fill="x", ipady=4)
        return entry

    def combo_box(self, label, values, default):
        tk.Label(self.form, text=label, bg="white", fg="#334155", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(3, 1))
        box = ttk.Combobox(self.form, values=values, state="readonly", font=("Segoe UI", 10), width=26)
        box.pack(fill="x", ipady=3)
        box.set(default)
        return box

    def date_box(self, label):
        tk.Label(self.form, text=label, bg="white", fg="#334155", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(3, 1))

        if DateEntry is None:
            entry = tk.Entry(self.form, bg="#F1F5F9", fg="#0F172A", font=("Segoe UI", 10), relief="flat", width=28)
            entry.insert(0, today_text())
            entry.pack(fill="x", ipady=4)
            return entry

        picker = DateEntry(
            self.form,
            date_pattern="yyyy-mm-dd",
            font=("Segoe UI", 10),
            width=26,
            background="#0F172A",
            foreground="white",
            borderwidth=2
        )
        picker.pack(fill="x", ipady=3)
        return picker

    def get_warning_days(self):
        try:
            return int(self.db.get_setting("expiry_warning_days"))
        except Exception:
            return 7

    def get_low_stock_limit(self):
        try:
            return int(self.db.get_setting("low_stock_limit"))
        except Exception:
            return 5

    def get_status(self, expiry_date):
        left = days_left(expiry_date)
        warning_days = self.get_warning_days()

        if left < 0:
            return "Expired"
        if left == 0:
            return "Expires today"
        if left <= warning_days:
            return f"{left} day(s) left"
        return "Safe"

    def get_auto_discount(self, expiry_date):
        left = days_left(expiry_date)

        if left < 0:
            return 0
        if left == 0:
            return 50
        if left <= 2:
            return 30
        if left <= self.get_warning_days():
            return 10
        return 0

    def stock_status(self, quantity):
        if int(quantity) <= self.get_low_stock_limit():
            return "Low Stock"
        return "OK"

    def reorder_status(self, quantity):
        if int(quantity) <= self.get_low_stock_limit():
            return "Reorder"
        return "No"

    def waste_value(self, quantity, expiry_date, price):
        if days_left(expiry_date) < 0:
            return int(quantity) * float(price)
        return 0

    def auto_set_discount(self):
        if self.user_changed_discount:
            self.update_discount_preview()
            return

        try:
            discount = self.get_auto_discount(self.expiry_entry.get().strip())
            self.discount_box.set(f"{discount}%")
        except Exception:
            self.discount_box.set("0%")

        self.update_discount_preview()

    def manual_discount_changed(self, event=None):
        self.user_changed_discount = True
        self.update_discount_preview()

    def update_discount_preview(self):
        try:
            price = float(self.price_entry.get().strip())
            discount = discount_to_number(self.discount_box.get())
            self.price_label.config(text=f"Price After Discount: {format_money(discounted_price(price, discount))}")
        except Exception:
            self.price_label.config(text="Price After Discount: £0.00")

    def get_form_data(self):
        barcode = self.barcode_entry.get().strip()
        name = self.name_entry.get().strip()
        category = self.category_box.get().strip()
        supplier = self.supplier_entry.get().strip()
        batch_code = self.batch_entry.get().strip()
        quantity = self.quantity_entry.get().strip()
        expiry = self.expiry_entry.get().strip()
        price = self.price_entry.get().strip()
        discount = discount_to_number(self.discount_box.get())

        if not name or not category or not quantity or not expiry or not price:
            messagebox.showerror("Error", "Please fill in all required fields.")
            return None

        if category == "Select Category":
            messagebox.showerror("Error", "Please choose a valid category.")
            return None

        try:
            quantity = int(quantity)
            if quantity < 0:
                raise ValueError
        except Exception:
            messagebox.showerror("Error", "Quantity must be a valid positive number.")
            return None

        try:
            parse_date(expiry)
        except Exception:
            messagebox.showerror("Error", "Invalid expiry date.")
            return None

        try:
            price = float(price)
            if price < 0:
                raise ValueError
        except Exception:
            messagebox.showerror("Error", "Price must be a valid positive number.")
            return None

        return {
            "barcode": barcode,
            "name": name,
            "category": category,
            "supplier": supplier,
            "batch_code": batch_code,
            "quantity": quantity,
            "expiry_date": expiry,
            "price": price,
            "discount_percent": discount
        }

    def refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)

        rows = self.db.query("""
            SELECT 
                b.id AS batch_id,
                p.id AS product_id,
                p.barcode,
                p.name,
                p.category,
                p.supplier,
                b.batch_code,
                b.quantity,
                b.expiry_date,
                b.price,
                b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            ORDER BY b.expiry_date ASC, p.name ASC
        """)

        search = self.search_entry.get().strip().lower()
        selected_filter = self.filter_box.get()

        total_batches = 0
        expiring = 0
        expired = 0
        low_stock = 0
        discounted = 0
        stock_value = 0
        waste_total = 0
        products_to_check = 0

        for row in rows:
            try:
                batch_id = row["batch_id"]
                barcode = row["barcode"] or ""
                name = row["name"]
                category = row["category"]
                supplier = row["supplier"] or ""
                batch_code = row["batch_code"] or ""
                quantity = int(row["quantity"])
                expiry_date = row["expiry_date"]
                price = float(row["price"])
                discount = int(row["discount_percent"])

                left = days_left(expiry_date)
                status = self.get_status(expiry_date)
                final_price = discounted_price(price, discount)
                stock_status = self.stock_status(quantity)
                reorder = self.reorder_status(quantity)
                waste = self.waste_value(quantity, expiry_date, price)

                total_batches += 1
                stock_value += quantity * price
                waste_total += waste

                if left < 0:
                    expired += 1
                elif left <= self.get_warning_days():
                    expiring += 1

                if stock_status == "Low Stock":
                    low_stock += 1

                if discount > 0:
                    discounted += 1

                searchable = f"{barcode} {name} {category} {supplier} {batch_code}".lower()

                if search and search not in searchable:
                    continue

                if selected_filter == "Expiring Soon" and not (0 <= left <= self.get_warning_days()):
                    continue
                if selected_filter == "Expired" and left >= 0:
                    continue
                if selected_filter == "Safe" and left <= self.get_warning_days():
                    continue
                if selected_filter == "Low Stock" and stock_status != "Low Stock":
                    continue
                if selected_filter == "Discounted" and discount == 0:
                    continue
                if selected_filter == "Reorder" and reorder != "Reorder":
                    continue

                if left < 0:
                    tag = "expired"
                elif stock_status == "Low Stock":
                    tag = "low"
                elif left <= self.get_warning_days():
                    tag = "soon"
                else:
                    tag = "safe"

                self.table.insert(
                    "",
                    "end",
                    iid=str(batch_id),
                    values=(
                        batch_id,
                        barcode,
                        name,
                        category,
                        supplier,
                        batch_code,
                        quantity,
                        expiry_date,
                        format_money(price),
                        status,
                        f"{discount}%",
                        format_money(final_price),
                        stock_status,
                        reorder,
                        format_money(waste)
                    ),
                    tags=(tag,)
                )

            except Exception:
                continue

        products_to_check = expiring + expired + low_stock

        if self.current_role == "Staff":
            self.total_label.config(text=str(products_to_check))
        else:
            self.total_label.config(text=str(total_batches))

        self.expiring_label.config(text=str(expiring))
        self.expired_label.config(text=str(expired))
        self.low_stock_label.config(text=str(low_stock))

        if self.discounted_label:
            self.discounted_label.config(text=str(discounted))
        if self.stock_value_label:
            self.stock_value_label.config(text=format_money(stock_value))
        if self.waste_label:
            self.waste_label.config(text=format_money(waste_total))

    def load_selected_batch(self, event=None):
        selected = self.table.selection()

        if not selected:
            return

        batch_id = int(selected[0])
        row = self.db.one("""
            SELECT 
                b.id AS batch_id,
                p.id AS product_id,
                p.barcode,
                p.name,
                p.category,
                p.supplier,
                b.batch_code,
                b.quantity,
                b.expiry_date,
                b.price,
                b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            WHERE b.id = ?
        """, (batch_id,))

        if not row:
            return

        self.selected_batch_id = row["batch_id"]
        self.selected_product_id = row["product_id"]

        self.clear_form_only()

        self.barcode_entry.insert(0, row["barcode"] or "")
        self.name_entry.insert(0, row["name"])
        self.category_box.set(row["category"])
        self.supplier_entry.insert(0, row["supplier"] or "")
        self.batch_entry.insert(0, row["batch_code"] or "")
        self.quantity_entry.insert(0, str(row["quantity"]))

        if DateEntry is None:
            self.expiry_entry.delete(0, tk.END)
            self.expiry_entry.insert(0, row["expiry_date"])
        else:
            self.expiry_entry.set_date(parse_date(row["expiry_date"]))

        self.price_entry.insert(0, str(row["price"]))
        self.discount_box.set(f"{int(row['discount_percent'])}%")

        self.user_changed_discount = False
        self.update_discount_preview()

    def save_batch(self):
        if self.current_role == "Staff":
            messagebox.showerror("Permission Denied", "Staff users cannot add or update stock.")
            return

        data = self.get_form_data()
        if data is None:
            return

        if self.selected_batch_id is None:
            product_id = self.find_or_create_product(data)

            self.db.execute("""
                INSERT INTO stock_batches
                (product_id, batch_code, quantity, expiry_date, price, discount_percent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                product_id,
                data["batch_code"],
                data["quantity"],
                data["expiry_date"],
                data["price"],
                data["discount_percent"],
                now_text()
            ))

            self.db.add_audit(
                self.current_user,
                self.current_role,
                "ADD_BATCH",
                f"Added {data['name']} batch {data['batch_code']} qty {data['quantity']}"
            )

            message = "New product batch added successfully."

        else:
            self.db.execute("""
                UPDATE products
                SET barcode = ?, name = ?, category = ?, supplier = ?
                WHERE id = ?
            """, (
                data["barcode"],
                data["name"],
                data["category"],
                data["supplier"],
                self.selected_product_id
            ))

            self.db.execute("""
                UPDATE stock_batches
                SET batch_code = ?, quantity = ?, expiry_date = ?, price = ?, discount_percent = ?
                WHERE id = ?
            """, (
                data["batch_code"],
                data["quantity"],
                data["expiry_date"],
                data["price"],
                data["discount_percent"],
                self.selected_batch_id
            ))

            self.db.add_audit(
                self.current_user,
                self.current_role,
                "UPDATE_BATCH",
                f"Updated {data['name']} batch ID {self.selected_batch_id}"
            )

            message = "Selected product batch updated successfully."

        self.clear_inputs()
        self.refresh_table()
        messagebox.showinfo("Success", message)

    def find_or_create_product(self, data):
        product = None

        if data["barcode"]:
            product = self.db.one("SELECT id FROM products WHERE barcode = ? AND name = ?", (data["barcode"], data["name"]))

        if not product:
            product = self.db.one("SELECT id FROM products WHERE name = ? AND category = ?", (data["name"], data["category"]))

        if product:
            product_id = product["id"]
            self.db.execute("""
                UPDATE products
                SET barcode = ?, supplier = ?
                WHERE id = ?
            """, (data["barcode"], data["supplier"], product_id))
            return product_id

        cur = self.db.execute("""
            INSERT INTO products (barcode, name, category, supplier, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["barcode"],
            data["name"],
            data["category"],
            data["supplier"],
            now_text()
        ))

        return cur.lastrowid

    def remove_selected_batch(self):
        selected = self.table.selection()

        if not selected:
            messagebox.showerror("Error", "Please select a product batch to remove.")
            return

        batch_id = int(selected[0])

        row = self.db.one("""
            SELECT 
                b.id AS batch_id,
                p.barcode,
                p.name,
                p.category,
                p.supplier,
                b.batch_code,
                b.quantity,
                b.expiry_date,
                b.price,
                b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            WHERE b.id = ?
        """, (batch_id,))

        if not row:
            messagebox.showerror("Error", "Selected batch was not found.")
            return

        reason = self.ask_remove_reason()
        if not reason:
            return

        if not messagebox.askyesno("Confirm Remove", f"Remove '{row['name']}' batch ID {batch_id}?"):
            return

        self.db.execute("""
            INSERT INTO removed_stock
            (product_name, barcode, category, supplier, batch_code, quantity, expiry_date, price, discount_percent, reason, removed_by, removed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row["name"],
            row["barcode"] or "",
            row["category"],
            row["supplier"] or "",
            row["batch_code"] or "",
            row["quantity"],
            row["expiry_date"],
            row["price"],
            row["discount_percent"],
            reason,
            self.current_user,
            now_text()
        ))

        self.db.execute("DELETE FROM stock_batches WHERE id = ?", (batch_id,))

        self.db.add_audit(
            self.current_user,
            self.current_role,
            "REMOVE_BATCH",
            f"Removed {row['name']} batch ID {batch_id}. Reason: {reason}"
        )

        self.clear_inputs()
        self.refresh_table()
        messagebox.showinfo("Removed", "Product batch removed and saved to history.")

    def ask_remove_reason(self):
        win = tk.Toplevel(self.root)
        win.title("Remove Reason")
        win.geometry("360x220")
        win.configure(bg="white")
        win.grab_set()

        reason_var = tk.StringVar(value=REMOVE_REASONS[0])

        tk.Label(win, text="Select remove reason", bg="white", fg="#0F172A", font=("Segoe UI", 14, "bold")).pack(pady=(22, 12))

        box = ttk.Combobox(win, values=REMOVE_REASONS, textvariable=reason_var, state="readonly", width=28)
        box.pack(ipady=5)

        result = {"reason": None}

        def confirm():
            result["reason"] = reason_var.get()
            win.destroy()

        def cancel():
            win.destroy()

        row = tk.Frame(win, bg="white")
        row.pack(pady=22)

        self.button(row, "Confirm", confirm, "#059669").pack(side="left", padx=6)
        self.button(row, "Cancel", cancel, "#64748B").pack(side="left", padx=6)

        self.root.wait_window(win)
        return result["reason"]

    def clear_form_only(self):
        self.barcode_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.category_box.set("Select Category")
        self.supplier_entry.delete(0, tk.END)
        self.batch_entry.delete(0, tk.END)
        self.quantity_entry.delete(0, tk.END)

        if DateEntry is None:
            self.expiry_entry.delete(0, tk.END)
            self.expiry_entry.insert(0, today_text())
        else:
            self.expiry_entry.set_date(date.today())

        self.price_entry.delete(0, tk.END)
        self.discount_box.set("0%")
        self.price_label.config(text="Price After Discount: £0.00")

    def clear_inputs(self):
        self.clear_form_only()
        self.selected_batch_id = None
        self.selected_product_id = None
        self.user_changed_discount = False

        for item in self.table.selection():
            self.table.selection_remove(item)

    def show_startup_alerts(self):
        rows = self.db.query("""
            SELECT b.expiry_date, b.quantity
            FROM stock_batches b
        """)

        expired = 0
        expiring = 0
        low_stock = 0

        for row in rows:
            try:
                left = days_left(row["expiry_date"])
                if left < 0:
                    expired += 1
                elif left <= self.get_warning_days():
                    expiring += 1

                if int(row["quantity"]) <= self.get_low_stock_limit():
                    low_stock += 1
            except Exception:
                continue

        if expired or expiring or low_stock:
            messagebox.showinfo(
                "Today’s Alerts",
                f"Expired batches: {expired}\nExpiring soon: {expiring}\nLow stock: {low_stock}"
            )

    def show_today_checklist(self):
        rows = self.db.query("""
            SELECT p.name, b.quantity, b.expiry_date, b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            ORDER BY b.expiry_date ASC
        """)

        win = tk.Toplevel(self.root)
        win.title("Today Checklist")
        win.geometry("720x560")
        win.configure(bg="#F8FAFC")

        box = tk.Text(win, bg="white", fg="#0F172A", font=("Segoe UI", 10), relief="flat", padx=18, pady=18)
        box.pack(fill="both", expand=True, padx=20, pady=20)

        box.insert(tk.END, "TODAY CHECKLIST\n\n")

        sections = {
            "EXPIRED PRODUCTS": [],
            "EXPIRING TODAY": [],
            "EXPIRING WITHIN 3 DAYS": []
        }

        for row in rows:
            try:
                left = days_left(row["expiry_date"])
                line = f"{row['name']} | Qty: {row['quantity']} | Expiry: {row['expiry_date']} | Suggested discount: {self.get_auto_discount(row['expiry_date'])}%\n"

                if left < 0:
                    sections["EXPIRED PRODUCTS"].append("Remove: " + line)
                elif left == 0:
                    sections["EXPIRING TODAY"].append("Check: " + line)
                elif left <= 3:
                    sections["EXPIRING WITHIN 3 DAYS"].append("Monitor: " + line)
            except Exception:
                continue

        for title, lines in sections.items():
            box.insert(tk.END, title + "\n")
            if lines:
                for line in lines:
                    box.insert(tk.END, line)
            else:
                box.insert(tk.END, "No items.\n")
            box.insert(tk.END, "\n")

        box.config(state="disabled")

    def show_removed_history(self):
        rows = self.db.query("SELECT * FROM removed_stock ORDER BY removed_at DESC LIMIT 300")
        self.show_rows_window(
            "Removed Product History",
            rows,
            ["id", "product_name", "barcode", "category", "batch_code", "quantity", "expiry_date", "price", "reason", "removed_by", "removed_at"]
        )

    def show_audit_logs(self):
        rows = self.db.query("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 300")
        self.show_rows_window(
            "Audit Logs",
            rows,
            ["id", "username", "role", "action", "details", "created_at"]
        )

    def show_rows_window(self, title, rows, columns):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("1100x600")
        win.configure(bg="#F8FAFC")

        card = tk.Frame(win, bg="white", padx=12, pady=12)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        tree = ttk.Treeview(card, columns=columns, show="headings")

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=130, anchor="center")

        for row in rows:
            tree.insert("", "end", values=[row[col] for col in columns])

        y = ttk.Scrollbar(card, orient="vertical", command=tree.yview)
        x = ttk.Scrollbar(card, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)

        tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")

        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)

    def show_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.geometry("460x360")
        win.configure(bg="white")
        win.grab_set()

        tk.Label(win, text="Admin Settings", bg="white", fg="#0F172A", font=("Segoe UI", 18, "bold")).pack(pady=20)

        fields = {}

        for key, label in [
            ("shop_name", "Shop Name"),
            ("expiry_warning_days", "Expiry Warning Days"),
            ("low_stock_limit", "Low Stock Limit"),
            ("currency", "Currency")
        ]:
            tk.Label(win, text=label, bg="white", fg="#334155", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=35)
            entry = tk.Entry(win, bg="#F1F5F9", relief="flat", font=("Segoe UI", 10), width=35)
            entry.insert(0, self.db.get_setting(key))
            entry.pack(ipady=6, pady=(3, 10), padx=35)
            fields[key] = entry

        def save():
            for key, entry in fields.items():
                self.db.set_setting(key, entry.get().strip())

            self.db.add_audit(self.current_user, self.current_role, "UPDATE_SETTINGS", "Updated app settings")
            win.destroy()
            self.show_dashboard()
            messagebox.showinfo("Saved", "Settings updated.")

        self.button(win, "Save Settings", save, "#059669").pack(pady=10)

    def show_users(self):
        win = tk.Toplevel(self.root)
        win.title("User Management")
        win.geometry("700x520")
        win.configure(bg="#F8FAFC")

        card = tk.Frame(win, bg="white", padx=15, pady=15)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        tree = ttk.Treeview(card, columns=("id", "username", "full_name", "role", "active"), show="headings", height=10)
        for col in ("id", "username", "full_name", "role", "active"):
            tree.heading(col, text=col)
            tree.column(col, width=120, anchor="center")

        tree.pack(fill="x", pady=(0, 15))

        def load_users():
            for item in tree.get_children():
                tree.delete(item)

            for row in self.db.query("SELECT id, username, full_name, role, active FROM users ORDER BY username"):
                tree.insert("", "end", values=(row["id"], row["username"], row["full_name"], row["role"], row["active"]))

        form = tk.Frame(card, bg="white")
        form.pack(fill="x")

        username = tk.Entry(form, bg="#F1F5F9", relief="flat", font=("Segoe UI", 10))
        password = tk.Entry(form, bg="#F1F5F9", relief="flat", font=("Segoe UI", 10))
        full_name = tk.Entry(form, bg="#F1F5F9", relief="flat", font=("Segoe UI", 10))
        role = ttk.Combobox(form, values=["Admin", "Staff"], state="readonly")
        role.set("Staff")

        for i, (label, widget) in enumerate([
            ("Username", username),
            ("Password", password),
            ("Full Name", full_name),
            ("Role", role)
        ]):
            tk.Label(form, text=label, bg="white", fg="#334155", font=("Segoe UI", 9, "bold")).grid(row=0, column=i, sticky="w", padx=5)
            widget.grid(row=1, column=i, padx=5, ipady=5)

        def add_user():
            if not username.get().strip() or not password.get().strip() or not full_name.get().strip():
                messagebox.showerror("Error", "Fill username, password and full name.")
                return

            try:
                self.db.execute("""
                    INSERT INTO users (username, password_hash, full_name, role, active, created_at)
                    VALUES (?, ?, ?, ?, 1, ?)
                """, (
                    username.get().strip(),
                    hash_password(password.get().strip()),
                    full_name.get().strip(),
                    role.get(),
                    now_text()
                ))
                self.db.add_audit(self.current_user, self.current_role, "ADD_USER", f"Added user {username.get().strip()}")
                load_users()
                messagebox.showinfo("Added", "User added.")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists.")

        def toggle_active():
            selected = tree.selection()
            if not selected:
                messagebox.showerror("Error", "Select a user.")
                return

            values = tree.item(selected[0], "values")
            user_id = values[0]
            active = int(values[4])
            new_active = 0 if active == 1 else 1

            self.db.execute("UPDATE users SET active = ? WHERE id = ?", (new_active, user_id))
            self.db.add_audit(self.current_user, self.current_role, "TOGGLE_USER", f"Changed active status for user ID {user_id}")
            load_users()

        btns = tk.Frame(card, bg="white")
        btns.pack(fill="x", pady=18)

        self.button(btns, "Add User", add_user, "#059669").pack(side="left", padx=5)
        self.button(btns, "Enable/Disable Selected", toggle_active, "#EF4444").pack(side="left", padx=5)

        load_users()

    def backup_database(self):
        os.makedirs(BACKUP_FOLDER, exist_ok=True)
        backup_name = f"expiryguard_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        backup_path = os.path.join(BACKUP_FOLDER, backup_name)
        shutil.copy2(DB_FILE, backup_path)

        self.db.add_audit(self.current_user, self.current_role, "BACKUP", f"Created backup {backup_name}")
        messagebox.showinfo("Backup Created", f"Backup saved in:\n{backup_path}")

    def export_expiry_report(self):
        rows = self.db.query("""
            SELECT 
                p.barcode, p.name, p.category, p.supplier,
                b.batch_code, b.quantity, b.expiry_date, b.price, b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            ORDER BY b.expiry_date ASC
        """)

        report = []
        for row in rows:
            try:
                left = days_left(row["expiry_date"])
                discount = int(row["discount_percent"])

                if left <= self.get_warning_days() or discount > 0:
                    report.append(row)
            except Exception:
                continue

        if not report:
            messagebox.showinfo("Info", "No expiry report data to export.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], title="Save Expiry Report")
        if not file_path:
            return

        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "barcode", "name", "category", "supplier", "batch_code", "quantity",
                "expiry_date", "status", "discount_percent", "price",
                "price_after_discount", "waste_value", "stock_status", "reorder"
            ])

            for row in report:
                price = float(row["price"])
                discount = int(row["discount_percent"])
                writer.writerow([
                    row["barcode"] or "",
                    row["name"],
                    row["category"],
                    row["supplier"] or "",
                    row["batch_code"] or "",
                    row["quantity"],
                    row["expiry_date"],
                    self.get_status(row["expiry_date"]),
                    discount,
                    price,
                    discounted_price(price, discount),
                    self.waste_value(row["quantity"], row["expiry_date"], price),
                    self.stock_status(row["quantity"]),
                    self.reorder_status(row["quantity"])
                ])

        self.db.add_audit(self.current_user, self.current_role, "EXPORT_EXPIRY_REPORT", file_path)
        messagebox.showinfo("Exported", "Expiry report exported successfully.")

    def import_csv(self):
        if self.current_role != "Admin":
            messagebox.showerror("Permission Denied", "Only admin can import products.")
            return

        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")], title="Choose CSV file")
        if not file_path:
            return

        imported = 0
        skipped = 0

        with open(file_path, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            required = {"name", "category", "quantity", "expiry_date", "price"}

            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                messagebox.showerror("CSV Error", "CSV must include: name, category, quantity, expiry_date, price")
                return

            for row in reader:
                try:
                    data = {
                        "barcode": row.get("barcode", "").strip(),
                        "name": row["name"].strip(),
                        "category": row["category"].strip(),
                        "supplier": row.get("supplier", "").strip(),
                        "batch_code": row.get("batch_code", "").strip(),
                        "quantity": int(row["quantity"]),
                        "expiry_date": row["expiry_date"].strip(),
                        "price": float(row["price"]),
                        "discount_percent": int(row.get("discount_percent", "") or self.get_auto_discount(row["expiry_date"].strip()))
                    }

                    if data["category"] not in CATEGORIES:
                        skipped += 1
                        continue

                    parse_date(data["expiry_date"])

                    product_id = self.find_or_create_product(data)

                    self.db.execute("""
                        INSERT INTO stock_batches
                        (product_id, batch_code, quantity, expiry_date, price, discount_percent, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        product_id,
                        data["batch_code"],
                        data["quantity"],
                        data["expiry_date"],
                        data["price"],
                        data["discount_percent"],
                        now_text()
                    ))

                    imported += 1

                except Exception:
                    skipped += 1

        self.db.add_audit(self.current_user, self.current_role, "IMPORT_CSV", f"Imported {imported}, skipped {skipped}")
        self.refresh_table()
        messagebox.showinfo("Import Complete", f"Imported: {imported}\nSkipped: {skipped}")

    def export_csv(self):
        rows = self.db.query("""
            SELECT 
                p.barcode, p.name, p.category, p.supplier,
                b.batch_code, b.quantity, b.expiry_date, b.price, b.discount_percent
            FROM stock_batches b
            JOIN products p ON p.id = b.product_id
            ORDER BY p.name
        """)

        if not rows:
            messagebox.showinfo("Info", "No products to export.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], title="Save CSV")
        if not file_path:
            return

        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "barcode", "name", "category", "supplier", "batch_code", "quantity",
                "expiry_date", "price", "discount_percent", "status",
                "price_after_discount", "stock_status", "reorder", "waste_value"
            ])

            for row in rows:
                price = float(row["price"])
                discount = int(row["discount_percent"])
                writer.writerow([
                    row["barcode"] or "",
                    row["name"],
                    row["category"],
                    row["supplier"] or "",
                    row["batch_code"] or "",
                    row["quantity"],
                    row["expiry_date"],
                    price,
                    discount,
                    self.get_status(row["expiry_date"]),
                    discounted_price(price, discount),
                    self.stock_status(row["quantity"]),
                    self.reorder_status(row["quantity"]),
                    self.waste_value(row["quantity"], row["expiry_date"], price)
                ])

        self.db.add_audit(self.current_user, self.current_role, "EXPORT_CSV", file_path)
        messagebox.showinfo("Exported", "CSV exported successfully.")


if __name__ == "__main__":
    root = tk.Tk()
    app = ExpiryGuardApp(root)
    root.mainloop()
