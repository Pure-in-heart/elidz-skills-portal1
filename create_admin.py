import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db, User
from werkzeug.security import generate_password_hash
from datetime import datetime

def create_admin_user():
    with app.app_context():
        # Check if admin already exists
        existing_admin = User.query.filter_by(email='admin@elidz.com').first()
        if existing_admin:
            print("Admin user already exists!")
            return
        
        # Create admin user
        admin = User(
            email='admin@elidz.com',
            password_hash=generate_password_hash('T3ch_Supp0rt'),
            account_type='Admin',
            name='System',
            surname='Administrator',
            created_at=datetime.utcnow(),
            is_active=True
        )
        
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin user created successfully!")
        print("Email: admin@elidz.com")
        print("Password: T3ch_Supp0rt")

if __name__ == '__main__':
    create_admin_user()