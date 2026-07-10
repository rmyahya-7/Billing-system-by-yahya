import csv
from io import StringIO
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, request, flash, session, jsonify, Response
from sqlalchemy import func
from models import db, User, Product, Customer, Bill, BillItem

# Define Blueprints
auth_bp = Blueprint('auth', __name__)
main_bp = Blueprint('main', __name__)
products_bp = Blueprint('products', __name__)
customers_bp = Blueprint('customers', __name__)
billing_bp = Blueprint('billing', __name__)
reports_bp = Blueprint('reports', __name__)

# Authentication Decorator
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

# ==========================================
# 1. AUTHENTICATION ROUTES
# ==========================================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('main.dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash('Welcome back, Admin!', 'success')
            return redirect(url_for('main.dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


# ==========================================
# 2. DASHBOARD ROUTES
# ==========================================
@main_bp.route('/')
@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Calculate statistics
    total_products = Product.query.count()
    total_bills = Bill.query.count()
    
    # Calculate Today's Sales & Total Revenue
    today = datetime.utcnow().date()
    today_bills = Bill.query.filter(func.date(Bill.date) == today).all()
    today_sales = sum(b.grand_total for b in today_bills)
    
    all_bills = Bill.query.all()
    total_revenue = sum(b.grand_total for b in all_bills)
    
    # Fetch low stock products (threshold <= 10)
    low_stock = Product.query.filter(Product.stock_quantity <= 10).limit(5).all()
    
    # Fetch recent transactions
    recent_bills = Bill.query.order_by(Bill.date.desc()).limit(5).all()
    
    return render_template(
        'dashboard.html',
        total_products=total_products,
        total_bills=total_bills,
        today_sales=round(today_sales, 2),
        total_revenue=round(total_revenue, 2),
        low_stock=low_stock,
        recent_bills=recent_bills
    )


# ==========================================
# 3. PRODUCT MANAGEMENT ROUTES
# ==========================================
@products_bp.route('/products', methods=['GET'])
@login_required
def list_products():
    search = request.args.get('search', '')
    if search:
        products = Product.query.filter(
            (Product.name.like(f"%{search}%")) | 
            (Product.category.like(f"%{search}%")) |
            (Product.barcode.like(f"%{search}%"))
        ).all()
    else:
        products = Product.query.all()
    return render_template('products.html', products=products, search=search)

@products_bp.route('/products/add', methods=['POST'])
@login_required
def add_product():
    name = request.form.get('name')
    category = request.form.get('category')
    price = float(request.form.get('price', 0))
    stock_quantity = int(request.form.get('stock_quantity', 0))
    gst_percentage = float(request.form.get('gst_percentage', 0))
    barcode = request.form.get('barcode') or None
    
    # Validation
    if price < 0 or stock_quantity < 0 or gst_percentage < 0:
        flash('Fields cannot have negative values.', 'danger')
        return redirect(url_for('products.list_products'))
        
    if barcode:
        existing = Product.query.filter_by(barcode=barcode).first()
        if existing:
            flash('Barcode already exists.', 'danger')
            return redirect(url_for('products.list_products'))
            
    product = Product(
        name=name, category=category, price=price, 
        stock_quantity=stock_quantity, gst_percentage=gst_percentage, 
        barcode=barcode
    )
    db.session.add(product)
    db.session.commit()
    flash('Product added successfully!', 'success')
    return redirect(url_for('products.list_products'))

@products_bp.route('/products/edit/<int:id>', methods=['POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    product.name = request.form.get('name')
    product.category = request.form.get('category')
    
    price = float(request.form.get('price', 0))
    stock_quantity = int(request.form.get('stock_quantity', 0))
    gst_percentage = float(request.form.get('gst_percentage', 0))
    
    if price < 0 or stock_quantity < 0 or gst_percentage < 0:
        flash('Fields cannot have negative values.', 'danger')
        return redirect(url_for('products.list_products'))
        
    barcode = request.form.get('barcode') or None
    if barcode and barcode != product.barcode:
        existing = Product.query.filter_by(barcode=barcode).first()
        if existing:
            flash('Barcode already exists.', 'danger')
            return redirect(url_for('products.list_products'))
            
    product.price = price
    product.stock_quantity = stock_quantity
    product.gst_percentage = gst_percentage
    product.barcode = barcode
    
    db.session.commit()
    flash('Product updated successfully!', 'success')
    return redirect(url_for('products.list_products'))

@products_bp.route('/products/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('products.list_products'))


# ==========================================
# 4. CUSTOMER MANAGEMENT ROUTES
# ==========================================
@customers_bp.route('/customers', methods=['GET'])
@login_required
def list_customers():
    search = request.args.get('search', '')
    if search:
        customers = Customer.query.filter(
            (Customer.name.like(f"%{search}%")) | 
            (Customer.phone.like(f"%{search}%")) |
            (Customer.email.like(f"%{search}%"))
        ).all()
    else:
        customers = Customer.query.all()
    return render_template('customers.html', customers=customers, search=search)

@customers_bp.route('/customers/add', methods=['POST'])
@login_required
def add_customer():
    name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    address = request.form.get('address')
    
    # Phone validation
    if not phone.isdigit() or len(phone) < 8:
        flash('Please enter a valid phone number.', 'danger')
        return redirect(url_for('customers.list_customers'))
        
    customer = Customer(name=name, phone=phone, email=email, address=address)
    db.session.add(customer)
    db.session.commit()
    flash('Customer added successfully!', 'success')
    return redirect(url_for('customers.list_customers'))

@customers_bp.route('/customers/edit/<int:id>', methods=['POST'])
@login_required
def edit_customer(id):
    customer = Customer.query.get_or_404(id)
    customer.name = request.form.get('name')
    phone = request.form.get('phone')
    
    if not phone.isdigit() or len(phone) < 8:
        flash('Please enter a valid phone number.', 'danger')
        return redirect(url_for('customers.list_customers'))
        
    customer.phone = phone
    customer.email = request.form.get('email')
    customer.address = request.form.get('address')
    
    db.session.commit()
    flash('Customer updated successfully!', 'success')
    return redirect(url_for('customers.list_customers'))

@customers_bp.route('/customers/delete/<int:id>', methods=['POST'])
@login_required
def delete_customer(id):
    customer = Customer.query.get_or_404(id)
    db.session.delete(customer)
    db.session.commit()
    flash('Customer deleted successfully!', 'success')
    return redirect(url_for('customers.list_customers'))


# ==========================================
# 5. BILLING & INVOICING ROUTES
# ==========================================
@billing_bp.route('/billing')
@login_required
def billing_page():
    customers = Customer.query.all()
    return render_template('billing.html', customers=customers)

@billing_bp.route('/billing/search-product')
@login_required
def search_product():
    query = request.args.get('q', '')
    barcode_mode = request.args.get('barcode', 'false') == 'true'
    
    if barcode_mode:
        product = Product.query.filter_by(barcode=query).first()
        if product:
            return jsonify([product.to_dict()])
        return jsonify([])
        
    products = Product.query.filter(
        (Product.name.like(f"%{query}%")) | 
        (Product.category.like(f"%{query}%")) |
        (Product.barcode.like(f"%{query}%"))
    ).limit(10).all()
    
    return jsonify([p.to_dict() for p in products])

@billing_bp.route('/billing/generate', methods=['POST'])
@login_required
def generate_bill():
    data = request.json
    if not data or 'items' not in data or not data['items']:
        return jsonify({'success': False, 'message': 'No items in the cart'}), 400
        
    customer_id = data.get('customer_id')
    # If customer_id is empty/null/string 'null', verify database fallback
    if customer_id in [None, '', 'null', 'None']:
        customer_id = None
    else:
        customer_id = int(customer_id)
        
    items_list = data['items']
    
    # Auto-generate Invoice Number: INV-YYYYMMDD-HHMMSS
    timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    invoice_number = f"INV-{timestamp}"
    
    subtotal = 0.0
    tax_amount = 0.0
    
    bill_items = []
    
    for item in items_list:
        p_id = int(item['product_id'])
        quantity = int(item['quantity'])
        
        product = db.session.get(Product, p_id)
        if not product:
            return jsonify({'success': False, 'message': f"Product ID {p_id} not found."}), 400
            
        if product.stock_quantity < quantity:
            return jsonify({
                'success': False, 
                'message': f"Insufficient stock for {product.name}. Available: {product.stock_quantity}, Requested: {quantity}"
            }), 400
            
        # Line Calculations
        line_price = product.price
        line_gst_pct = product.gst_percentage
        
        # Calculations: Grand total includes GST. Let's do:
        # Subtotal = Price * Quantity
        # GST Amount = Subtotal * (GST % / 100)
        # Total = Subtotal + GST Amount
        line_subtotal = round(line_price * quantity, 2)
        line_gst_amount = round(line_subtotal * (line_gst_pct / 100.0), 2)
        
        subtotal += line_subtotal
        tax_amount += line_gst_amount
        
        # Decrement stock
        product.stock_quantity -= quantity
        
        bill_item = BillItem(
            product_id=p_id,
            product_name=product.name,
            price=line_price,
            quantity=quantity,
            gst_percentage=line_gst_pct,
            gst_amount=line_gst_amount,
            subtotal=round(line_subtotal + line_gst_amount, 2)
        )
        bill_items.append(bill_item)
        
    grand_total = round(subtotal + tax_amount, 2)
    
    new_bill = Bill(
        invoice_number=invoice_number,
        customer_id=customer_id,
        subtotal=round(subtotal, 2),
        tax_amount=round(tax_amount, 2),
        grand_total=grand_total,
        items=bill_items
    )
    
    try:
        db.session.add(new_bill)
        db.session.commit()
        return jsonify({
            'success': True, 
            'invoice_number': invoice_number,
            'message': 'Bill generated successfully!'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f"Database error: {str(e)}"}), 500

@billing_bp.route('/invoice/<string:invoice_number>')
@login_required
def view_invoice(invoice_number):
    bill = Bill.query.filter_by(invoice_number=invoice_number).first_or_404()
    return render_template('invoice.html', bill=bill)


# ==========================================
# 6. BILL HISTORY ROUTES
# ==========================================
@billing_bp.route('/history')
@login_required
def billing_history():
    search_invoice = request.args.get('invoice', '')
    search_customer = request.args.get('customer', '')
    search_date = request.args.get('date', '')
    
    query = Bill.query.outerjoin(Customer)
    
    if search_invoice:
        query = query.filter(Bill.invoice_number.like(f"%{search_invoice}%"))
    if search_customer:
        query = query.filter(Customer.name.like(f"%{search_customer}%"))
    if search_date:
        # Match date strictly (YYYY-MM-DD)
        query = query.filter(func.date(Bill.date) == search_date)
        
    bills = query.order_by(Bill.date.desc()).all()
    return render_template(
        'history.html', 
        bills=bills, 
        search_invoice=search_invoice,
        search_customer=search_customer,
        search_date=search_date
    )

@billing_bp.route('/history/delete/<int:id>', methods=['POST'])
@login_required
def delete_bill(id):
    bill = Bill.query.get_or_404(id)
    # Restore stock when deleting invoice (optional but standard operational audit practice)
    for item in bill.items:
        if item.product_id:
            product = db.session.get(Product, item.product_id)
            if product:
                product.stock_quantity += item.quantity
                
    db.session.delete(bill)
    db.session.commit()
    flash('Bill deleted successfully and inventory stock restored.', 'success')
    return redirect(url_for('billing.billing_history'))


# ==========================================
# 7. ANALYTICS & REPORTS ROUTES
# ==========================================
@reports_bp.route('/reports')
@login_required
def reports_page():
    return render_template('reports.html')

@reports_bp.route('/reports/data')
@login_required
def get_reports_data():
    today = datetime.utcnow().date()
    
    # 1. Sales summaries
    today_sales = db.session.query(func.sum(Bill.grand_total)).filter(func.date(Bill.date) == today).scalar() or 0.0
    
    start_of_week = today - timedelta(days=today.weekday())
    weekly_sales = db.session.query(func.sum(Bill.grand_total)).filter(func.date(Bill.date) >= start_of_week).scalar() or 0.0
    
    start_of_month = today.replace(day=1)
    monthly_sales = db.session.query(func.sum(Bill.grand_total)).filter(func.date(Bill.date) >= start_of_month).scalar() or 0.0
    
    total_revenue = db.session.query(func.sum(Bill.grand_total)).scalar() or 0.0
    
    # 2. Best selling products (grouped by product_name/id)
    best_sellers = db.session.query(
        BillItem.product_name, 
        func.sum(BillItem.quantity).label('total_qty')
    ).group_by(BillItem.product_name).order_by(db.desc('total_qty')).limit(5).all()
    
    best_sellers_list = [{'product_name': name, 'quantity': qty} for name, qty in best_sellers]
    
    # 3. Low stock products
    low_stock = Product.query.filter(Product.stock_quantity <= 10).order_by(Product.stock_quantity.asc()).all()
    low_stock_list = [p.to_dict() for p in low_stock]
    
    # 4. Weekly sales breakdown (last 7 days sales data for chart)
    days_sales = []
    labels = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_total = db.session.query(func.sum(Bill.grand_total)).filter(func.date(Bill.date) == day).scalar() or 0.0
        days_sales.append(round(day_total, 2))
        labels.append(day.strftime('%a (%b %d)'))
        
    return jsonify({
        'today_sales': round(today_sales, 2),
        'weekly_sales': round(weekly_sales, 2),
        'monthly_sales': round(monthly_sales, 2),
        'total_revenue': round(total_revenue, 2),
        'best_sellers': best_sellers_list,
        'low_stock': low_stock_list,
        'chart_data': {
            'labels': labels,
            'sales': days_sales
        }
    })

@reports_bp.route('/reports/export-csv')
@login_required
def export_csv():
    # Fetch bills
    bills = Bill.query.order_by(Bill.date.desc()).all()
    
    # Create string buffer
    si = StringIO()
    cw = csv.writer(si)
    
    # Write header
    cw.writerow(['Invoice Number', 'Date', 'Customer Name', 'Subtotal', 'Tax Amount', 'Grand Total'])
    
    for bill in bills:
        cust_name = bill.customer.name if bill.customer else "Walk-in Customer"
        cw.writerow([
            bill.invoice_number, 
            bill.date.strftime('%Y-%m-%d %H:%M:%S'), 
            cust_name, 
            bill.subtotal, 
            bill.tax_amount, 
            bill.grand_total
        ])
        
    output = si.getvalue()
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=sales_report.csv"}
    )

@reports_bp.route('/reports/export-excel')
@login_required
def export_excel():
    # Excel compatibility via CSV with Tab Delimiters
    bills = Bill.query.order_by(Bill.date.desc()).all()
    
    si = StringIO()
    cw = csv.writer(si, delimiter='\t')
    
    # Write header
    cw.writerow(['Invoice Number', 'Date', 'Customer Name', 'Subtotal', 'Tax Amount', 'Grand Total'])
    
    for bill in bills:
        cust_name = bill.customer.name if bill.customer else "Walk-in Customer"
        cw.writerow([
            bill.invoice_number, 
            bill.date.strftime('%Y-%m-%d %H:%M:%S'), 
            cust_name, 
            bill.subtotal, 
            bill.tax_amount, 
            bill.grand_total
        ])
        
    output = si.getvalue()
    return Response(
        output,
        mimetype="application/vnd.ms-excel",
        headers={"Content-disposition": "attachment; filename=sales_report.xls"}
    )
