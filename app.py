import os
from flask import Flask
from config import Config
from models import db, User, Product, Customer, Bill, BillItem
from routes import auth_bp, main_bp, products_bp, customers_bp, billing_bp, reports_bp

def create_app():
    """Application factory function to initialize Flask and extensions."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize SQLAlchemy database instance
    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(reports_bp)

    # Register custom template filters
    @app.template_filter('currency')
    def currency_filter(value):
        """Format numerical values to currency syntax."""
        try:
            return f"${float(value):,.2f}"
        except (ValueError, TypeError):
            return "$0.00"

    # Auto-initialize database tables and seed initial admin user
    with app.app_context():
        # Ensure database directory exists
        db_dir = os.path.dirname(app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', ''))
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)

        # Create tables
        db.create_all()

        # Seed default admin user if none exists
        if not User.query.filter_by(role='admin').first():
            admin_user = User(username='admin', role='admin')
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("Default admin user created successfully! Username: admin, Password: admin123")

    return app

# Expose app instance
app = create_app()

if __name__ == '__main__':
    # Run server locally on port 5001 to avoid macOS AirPlay Receiver port 5000 conflict
    app.run(debug=True, port=5001)
