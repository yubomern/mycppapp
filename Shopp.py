#!/usr/bin/env python3
"""
pos_app.py

A minimal Point-Of-Sale example:
- SQLite database (products + sales)
- Product images handled by Pillow (thumbnails saved in ./images/)
- PyQt5 GUI to add products, build a cart and checkout
- Matplotlib chart embedded to show sales per product

Run: python pos_app.py
"""

import os
import sqlite3
import threading
import time
from datetime import datetime
from io import BytesIO

from PIL import Image

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QListWidget, QListWidgetItem,
    QHBoxLayout, QVBoxLayout, QGridLayout, QLineEdit, QMessageBox, QFileDialog,
    QSpinBox, QComboBox, QFormLayout, QMainWindow, QFrame
)

# Matplotlib embedding
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# -----------------------
# Config & Helpers
# -----------------------
DB_FILE = "pos.db"
IMAGES_DIR = "images"
THUMB_SIZE = (120, 120)

os.makedirs(IMAGES_DIR, exist_ok=True)


def ensure_db():
    """Create DB and tables if missing."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        image_path TEXT
    );
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        total REAL NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)
    conn.commit()
    conn.close()


def save_image_and_thumbnail(source_path: str) -> str:
    """Save chosen image into images folder and create a thumbnail.
       Returns the stored image path (relative).
    """
    try:
        with Image.open(source_path) as im:
            # Ensure unique filename
            base = os.path.basename(source_path)
            name, ext = os.path.splitext(base)
            timestamp = int(time.time() * 1000)
            new_name = f"{name}_{timestamp}{ext}"
            dest_path = os.path.join(IMAGES_DIR, new_name)

            # Save original (can also resize if needed)
            im.save(dest_path)

            # create a thumbnail for quick display (overwrite or keep separate)
            thumb = im.copy()
            thumb.thumbnail(THUMB_SIZE)
            thumb_path = os.path.join(IMAGES_DIR, f"thumb_{new_name}")
            thumb.save(thumb_path)

            # We will store the path to the thumbnail for UI loading
            return thumb_path
    except Exception as e:
        print("Error saving image:", e)
        return None


# -----------------------
# Product Domain (OOP)
# -----------------------
class Product:
    """Simple product representation."""

    # static/class variable (default currency, shared by all)
    currency = "€"

    def __init__(self, product_id: int, name: str, price: float, image_path: str = None):
        self.id = product_id
        self.name = name
        self.price = float(price)
        self.image_path = image_path

    def display_price(self) -> str:
        return f"{self.price:.2f} {Product.currency}"

    @staticmethod
    def from_row(row):
        """Factory method: create Product from DB row tuple."""
        pid, name, price, image_path = row
        return Product(pid, name, price, image_path)


# -----------------------
# Database Access Layer
# -----------------------
class Database:
    """Thin wrapper over sqlite3 for our use-case."""

    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file
        self._ensure()

    def _ensure(self):
        ensure_db()

    def execute(self, query, params=(), commit=False):
        conn = sqlite3.connect(self.db_file)
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        if commit:
            conn.commit()
        conn.close()
        return rows

    # product operations
    def add_product(self, name: str, price: float, image_path: str = None):
        self.execute(
            "INSERT INTO products (name, price, image_path) VALUES (?, ?, ?)",
            (name, price, image_path),
            commit=True
        )

    def list_products(self):
        rows = self.execute("SELECT id, name, price, image_path FROM products ORDER BY name")
        return [Product.from_row(r) for r in rows]

    def get_product(self, product_id: int):
        rows = self.execute("SELECT id, name, price, image_path FROM products WHERE id = ?", (product_id,))
        if rows:
            return Product.from_row(rows[0])
        return None

    # sales operations
    def record_sale(self, product_id: int, quantity: int, total: float):
        now = datetime.utcnow().isoformat()
        self.execute(
            "INSERT INTO sales (product_id, quantity, total, created_at) VALUES (?, ?, ?, ?)",
            (product_id, quantity, total, now),
            commit=True
        )

    def sales_summary(self):
        """Return aggregated sales totals by product id (id, name, qty, total)."""
        rows = self.execute("""
            SELECT p.id, p.name, SUM(s.quantity) as qty, SUM(s.total) as total
            FROM sales s
            JOIN products p ON p.id = s.product_id
            GROUP BY p.id, p.name
            ORDER BY total DESC
        """)
        return rows


# -----------------------
# Matplotlib Canvas
# -----------------------
class SalesChart(FigureCanvas):
    def __init__(self, parent=None, width=5, height=3, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)

    def plot_sales(self, db: Database):
        self.ax.clear()
        data = db.sales_summary()
        if not data:
            self.ax.text(0.5, 0.5, "No sales yet", ha="center", va="center")
            self.draw()
            return

        product_names = [row[1] for row in data]
        totals = [row[3] for row in data]

        # simple bar chart
        self.ax.barh(range(len(product_names)), totals)
        self.ax.set_yticks(range(len(product_names)))
        self.ax.set_yticklabels(product_names)
        self.ax.invert_yaxis()
        self.ax.set_xlabel(f"Sales ({Product.currency})")
        self.ax.set_title("Sales by Product (total revenue)")
        self.draw()


# -----------------------
# The Main PyQt App
# -----------------------
class POSMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vente Caisse - PyQt5 POS Example")
        self.setGeometry(150, 100, 1000, 600)
        self.db = Database()

        # data structures
        self.products = []  # loaded Product objects
        self.cart = {}      # product_id -> quantity

        # UI elements
        self._init_ui()
        self.load_products()
        self.update_product_list()
        self.refresh_cart()
        self.sales_chart.plot_sales(self.db)

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout()
        central.setLayout(main_layout)

        # LEFT: product management / list
        left_frame = QVBoxLayout()
        main_layout.addLayout(left_frame, 3)

        # Add product form
        form_label = QLabel("Add Product")
        form_label.setStyleSheet("font-weight:bold;")
        left_frame.addWidget(form_label)

        form = QFormLayout()
        self.input_name = QLineEdit()
        self.input_price = QLineEdit()
        self.input_image_path = QLineEdit()
        self.input_image_path.setReadOnly(True)
        self.btn_browse = QPushButton("Choose Image")
        self.btn_browse.clicked.connect(self.choose_image)

        form.addRow("Name:", self.input_name)
        form.addRow("Price:", self.input_price)
        h = QHBoxLayout()
        h.addWidget(self.input_image_path)
        h.addWidget(self.btn_browse)
        form.addRow("Image:", h)

        left_frame.addLayout(form)

        self.btn_add_product = QPushButton("Add Product")
        self.btn_add_product.clicked.connect(self.add_product)
        left_frame.addWidget(self.btn_add_product)

        left_frame.addSpacing(10)
        left_frame.addWidget(QLabel("Products:"))
        self.product_list_widget = QListWidget()
        self.product_list_widget.setIconSize(QSize(*THUMB_SIZE))
        left_frame.addWidget(self.product_list_widget)

        # Add to cart controls
        add_h = QHBoxLayout()
        self.spin_qty = QSpinBox()
        self.spin_qty.setMinimum(1)
        self.spin_qty.setMaximum(999)
        self.btn_add_to_cart = QPushButton("Add to Cart")
        self.btn_add_to_cart.clicked.connect(self.add_selected_product_to_cart)
        add_h.addWidget(QLabel("Qty:"))
        add_h.addWidget(self.spin_qty)
        add_h.addWidget(self.btn_add_to_cart)
        left_frame.addLayout(add_h)

        # RIGHT: cart and chart
        right_frame = QVBoxLayout()
        main_layout.addLayout(right_frame, 2)

        cart_label = QLabel("Cart")
        cart_label.setStyleSheet("font-weight:bold;")
        right_frame.addWidget(cart_label)

        self.cart_list_widget = QListWidget()
        right_frame.addWidget(self.cart_list_widget)

        # Cart actions
        cart_actions = QHBoxLayout()
        self.btn_remove_item = QPushButton("Remove Selected")
        self.btn_remove_item.clicked.connect(self.remove_selected_cart_item)
        self.btn_clear_cart = QPushButton("Clear Cart")
        self.btn_clear_cart.clicked.connect(self.clear_cart)
        cart_actions.addWidget(self.btn_remove_item)
        cart_actions.addWidget(self.btn_clear_cart)
        right_frame.addLayout(cart_actions)

        # Checkout
        checkout_h = QHBoxLayout()
        self.label_total = QLabel("Total: 0.00 " + Product.currency)
        self.btn_checkout = QPushButton("Checkout (Record Sale)")
        self.btn_checkout.clicked.connect(self.checkout)
        checkout_h.addWidget(self.label_total)
        checkout_h.addWidget(self.btn_checkout)
        right_frame.addLayout(checkout_h)

        # Separator and chart
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFrameShadow(QFrame.Sunken)
        right_frame.addWidget(sep)

        chart_label = QLabel("Sales Chart")
        chart_label.setStyleSheet("font-weight:bold;")
        right_frame.addWidget(chart_label)

        self.sales_chart = SalesChart(self, width=5, height=3, dpi=100)
        right_frame.addWidget(self.sales_chart)

        # bottom status
        self.status_label = QLabel("")
        self.statusBar().addWidget(self.status_label)

    # -----------------------
    # Product & UI methods
    # -----------------------
    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Product Image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            self.input_image_path.setText(path)

    def add_product(self):
        name = self.input_name.text().strip()
        price_text = self.input_price.text().strip()
        img_path_text = self.input_image_path.text().strip() or None

        if not name:
            QMessageBox.warning(self, "Validation", "Product name required.")
            return
        try:
            price = float(price_text)
            if price < 0:
                raise ValueError()
        except Exception:
            QMessageBox.warning(self, "Validation", "Invalid price.")
            return

        stored_img = None
        if img_path_text:
            stored_img = save_image_and_thumbnail(img_path_text)
            if not stored_img:
                QMessageBox.warning(self, "Image", "Failed to save image; skipping image.")
                stored_img = None

        self.db.add_product(name, price, stored_img)
        self.input_name.clear()
        self.input_price.clear()
        self.input_image_path.clear()
        self.load_products()
        self.update_product_list()
        self.status_label.setText(f"Added product: {name}")

    def load_products(self):
        self.products = self.db.list_products()

    def update_product_list(self):
        self.product_list_widget.clear()
        for p in self.products:
            item = QListWidgetItem(f"{p.name} — {p.display_price()}")
            # try load thumbnail
            if p.image_path and os.path.exists(p.image_path):
                pix = QPixmap(p.image_path)
                item.setIcon(QIcon(pix))
            self.product_list_widget.addItem(item)
            # store product id on item for later retrieval
            item.setData(Qt.UserRole, p.id)

    # -----------------------
    # Cart Methods
    # -----------------------
    def add_selected_product_to_cart(self):
        item = self.product_list_widget.currentItem()
        if not item:
            QMessageBox.information(self, "Select", "Please select a product first.")
            return
        pid = item.data(Qt.UserRole)
        qty = int(self.spin_qty.value())
        self.cart[pid] = self.cart.get(pid, 0) + qty
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_list_widget.clear()
        total = 0.0
        for pid, qty in self.cart.items():
            product = self.db.get_product(pid)
            if not product:
                continue
            line_total = product.price * qty
            total += line_total
            item_text = f"{product.name} x{qty} — {line_total:.2f} {Product.currency}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, pid)
            self.cart_list_widget.addItem(item)
        self.label_total.setText(f"Total: {total:.2f} {Product.currency}")

    def remove_selected_cart_item(self):
        item = self.cart_list_widget.currentItem()
        if not item:
            return
        pid = item.data(Qt.UserRole)
        if pid in self.cart:
            del self.cart[pid]
        self.refresh_cart()

    def clear_cart(self):
        self.cart = {}
        self.refresh_cart()

    # -----------------------
    # Checkout / Sales
    # -----------------------
    def checkout(self):
        if not self.cart:
            QMessageBox.information(self, "Cart", "Cart is empty.")
            return

        # disable button to avoid duplicate checkouts
        self.btn_checkout.setEnabled(False)
        self.status_label.setText("Processing checkout...")

        # run saving of sales in a background thread (so UI remains responsive)
        t = threading.Thread(target=self._process_checkout_thread, daemon=True)
        t.start()

    def _process_checkout_thread(self):
        """Background worker: record sales and simulate processing (sleep)."""
        try:
            # for each product in cart, record sale as a separate line
            for pid, qty in list(self.cart.items()):
                product = self.db.get_product(pid)
                if not product:
                    continue
                total = product.price * qty
                # Simulate some processing delay per item
                time.sleep(0.3)
                self.db.record_sale(pid, qty, total)

            # after recording, clear cart and refresh UI from main thread
            self.cart = {}

            # UI updates must be run in main thread (Qt)
            def finalize():
                self.refresh_cart()
                self.btn_checkout.setEnabled(True)
                self.sales_chart.plot_sales(self.db)
                self.status_label.setText("Checkout complete. Sales recorded.")

                QMessageBox.information(self, "Checkout", "Sale recorded successfully!")

            # call finalize on main thread
            QApplication.instance().postEvent(self, FunctionEvent(finalize))
        except Exception as e:
            print("Checkout error:", e)
            def error_ui():
                QMessageBox.critical(self, "Error", f"Checkout failed: {e}")
                self.btn_checkout.setEnabled(True)
            QApplication.instance().postEvent(self, FunctionEvent(error_ui))


# -----------------------
# Helper: Qt custom event to call functions on main thread
# -----------------------
from PyQt5.QtCore import QEvent


class FunctionEvent(QEvent):
    EVENT_TYPE = QEvent.Type(QEvent.registerEventType())

    def __init__(self, fn):
        super().__init__(FunctionEvent.EVENT_TYPE)
        self.fn = fn


def event_filter(app):
    """
    Installs an event filter that handles FunctionEvent and executes
    the provided Python callable in the main thread.
    """
    original_event = app.event

    def new_event(ev):
        if ev.type() == FunctionEvent.EVENT_TYPE:
            try:
                ev.fn()
            except Exception as e:
                print("FunctionEvent handler error:", e)
            return True
        return original_event(ev)

    app.event = new_event


# -----------------------
# Main entrypoint
# -----------------------
def main():
    ensure_db()
    app = QApplication([])

    # patch event to handle our custom FunctionEvent
    event_filter(app)

    win = POSMainWindow()
    win.show()
    app.exec_()


if __name__ == "__main__":
    main()
