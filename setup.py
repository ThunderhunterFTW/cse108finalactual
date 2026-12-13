#!/usr/bin/env python3
"""
Quick setup script for the forum application.
Run this after installing dependencies to initialize the database.
"""

import os
import sys
from app import app, db, User, ensure_database_schema

def setup():
    print("=" * 60)
    print("Text Forum Application - Setup")
    print("=" * 60)
    
    with app.app_context():
        if db.engine.dialect.name != 'sqlite':
            raise RuntimeError(
                'setup.py is for local SQLite only. For PostgreSQL, sign up and use '
                'flask --app app promote-admin USERNAME.'
            )
        print("\n✓ Initializing database...")
        ensure_database_schema()
        print("  Database created successfully!")
        
        # Check if admin exists
        admin = User.query.filter_by(username='admin').first()
        if admin:
            print("\n⚠ Admin user already exists.")
            response = input("Would you like to reset the admin password to 'admin123'? (y/n): ")
            if response.lower() == 'y':
                admin.set_password('admin123')
                db.session.commit()
                print("✓ Admin password reset to 'admin123'")
        else:
            print("\n✓ Creating default admin user...")
            admin = User(username='admin', email='admin@forum.local', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✓ Admin user created successfully!")
        
        print("\n" + "=" * 60)
        print("Setup Complete!")
        print("=" * 60)
        print("\nDefault Admin Credentials:")
        print("  Username: admin")
        print("  Password: admin123")
        print("\n⚠ IMPORTANT: Change this password immediately after first login!")
        print("\nTo start the application:")
        print("  python app.py")
        print("\nThen visit:")
        print("  http://localhost:5000")
        print("=" * 60)

if __name__ == '__main__':
    setup()
