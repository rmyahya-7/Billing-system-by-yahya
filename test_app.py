import unittest
import os
import json
from app import create_app
from models import db, User, Product, Customer, Bill, BillItem

class BillingSystemTestCase(unittest.TestCase):
    def setUp(self):
        """Set up in-memory database for isolated unit testing."""
        self.app = create_app()
        # Override Database URI to in-memory SQLite for testing speed and isolation
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Seed default admin user
            admin = User(username='testadmin', role='admin')
            admin.set_password('testpass')
            db.session.add(admin)
            
            # Seed mock product
            prod1 = Product(
                name='Smart Widget',
                category='Gadgets',
                price=10.0,
                stock_quantity=50,
                gst_percentage=10.0,
                barcode='11223344'
            )
            db.session.add(prod1)
            
            # Seed mock customer
            cust = Customer(
                name='Alice Smith',
                phone='12345678',
                email='alice@example.com',
                address='456 Test Ave'
            )
            db.session.add(cust)
            db.session.commit()

    def tearDown(self):
        """Clean up database after each test execution."""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def login_admin(self):
        """Helper to simulate admin session login."""
        return self.client.post('/login', data=dict(
            username='testadmin',
            password='testpass'
        ), follow_redirects=True)

    def test_admin_login(self):
        """Verify that admin credentials authorize successfully."""
        response = self.login_admin()
        self.assertIn(b'Dashboard Overview', response.data)

    def test_product_validation(self):
        """Ensure that negative numbers are blocked for products."""
        self.login_admin()
        
        # Test adding product with negative price
        response = self.client.post('/products/add', data=dict(
            name='Faulty Item',
            category='Tools',
            price=-5.0, # Negative Price
            stock_quantity=10,
            gst_percentage=5.0,
            barcode='0000'
        ), follow_redirects=True)
        
        self.assertIn(b'Fields cannot have negative values', response.data)

    def test_billing_calculations_and_stock(self):
        """Test billing engine calculations and automatic stock deductions."""
        self.login_admin()
        
        # Simulate creating an invoice for 5 units of 'Smart Widget' (Price: 10, GST: 10%)
        # Subtotal: 10 * 5 = 50
        # GST Amount: 50 * (10 / 100) = 5
        # Grand Total: 55.00
        payload = {
            'customer_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'quantity': 5
                }
            ]
        }
        
        response = self.client.post(
            '/billing/generate',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        
        # Verify database invoice entry calculations and remaining inventory
        with self.app.app_context():
            bill = Bill.query.filter_by(invoice_number=data['invoice_number']).first()
            self.assertIsNotNone(bill)
            self.assertEqual(bill.subtotal, 50.0)
            self.assertEqual(bill.tax_amount, 5.0)
            self.assertEqual(bill.grand_total, 55.0)
            
            # Remaining inventory should be 50 - 5 = 45 units
            product = db.session.get(Product, 1)
            self.assertEqual(product.stock_quantity, 45)

    def test_billing_insufficient_stock(self):
        """Verify that transactions exceeding catalog stock are rejected."""
        self.login_admin()
        
        # Try to buy 100 units of 'Smart Widget' when stock is 50
        payload = {
            'customer_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'quantity': 100
                }
            ]
        }
        
        response = self.client.post(
            '/billing/generate',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertFalse(data['success'])
        self.assertIn('Insufficient stock', data['message'])

if __name__ == '__main__':
    unittest.main()
