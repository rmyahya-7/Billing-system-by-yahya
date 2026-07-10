from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# Initialize db instance to be bound in app.py
db = SQLAlchemy()

class User(db.Model):
    """User model for admin authentication."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='admin', nullable=False)

    def set_password(self, password):
        """Hashes the password and saves it to password_hash."""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        """Verifies the password against the stored password hash."""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Serialize user object data to dictionary."""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role
        }

    def __repr__(self):
        return f"<User {self.username}>"


class Product(db.Model):
    """Product model representing active stock items."""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    gst_percentage = db.Column(db.Float, nullable=False, default=0.0)
    barcode = db.Column(db.String(50), unique=True, nullable=True)

    def to_dict(self):
        """Serialize product object data to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'price': self.price,
            'stock_quantity': self.stock_quantity,
            'gst_percentage': self.gst_percentage,
            'barcode': self.barcode
        }

    def __repr__(self):
        return f"<Product {self.name} - Stock: {self.stock_quantity}>"


class Customer(db.Model):
    """Customer model representing customers and their contact details."""
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=True)
    address = db.Column(db.Text, nullable=True)

    # Establish relationship to Bills
    bills = db.relationship('Bill', backref='customer', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        """Serialize customer object data to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'phone': self.phone,
            'email': self.email,
            'address': self.address
        }

    def __repr__(self):
        return f"<Customer {self.name}>"


class Bill(db.Model):
    """Bill model representing generating invoices."""
    __tablename__ = 'bills'

    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=True)
    
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    tax_amount = db.Column(db.Float, nullable=False, default=0.0)
    grand_total = db.Column(db.Float, nullable=False, default=0.0)

    # Establish relationship to BillItems
    items = db.relationship('BillItem', backref='bill', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        """Serialize bill metadata and customer info to dictionary."""
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'date': self.date.strftime('%Y-%m-%d %H:%M:%S'),
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if self.customer else "Walk-in Customer",
            'customer_phone': self.customer.phone if self.customer else "N/A",
            'subtotal': self.subtotal,
            'tax_amount': self.tax_amount,
            'grand_total': self.grand_total,
            'items': [item.to_dict() for item in self.items]
        }

    def __repr__(self):
        return f"<Bill {self.invoice_number} - Total: {self.grand_total}>"


class BillItem(db.Model):
    """BillItem model representing individual line items in a bill.
    Snapshot fields keep invoice details historical even if products change.
    """
    __tablename__ = 'bill_items'

    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='SET NULL'), nullable=True)
    
    # Snapshot fields for historical accuracy
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    gst_percentage = db.Column(db.Float, nullable=False)
    gst_amount = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

    def to_dict(self):
        """Serialize line item data to dictionary."""
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'price': self.price,
            'quantity': self.quantity,
            'gst_percentage': self.gst_percentage,
            'gst_amount': self.gst_amount,
            'subtotal': self.subtotal
        }

    def __repr__(self):
        return f"<BillItem {self.product_name} x {self.quantity}>"
