import os

class Config:
    """Configuration class for the Billing Management System."""
    # Secret key for session signing. In a production environment, this should be a secure random value.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'billing-system-super-secret-key-12345'
    
    # Path to the SQLite database file
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database', 'billing.db')
    
    # Disable tracking modifications to save memory and performance
    SQLALCHEMY_TRACK_MODIFICATIONS = False
