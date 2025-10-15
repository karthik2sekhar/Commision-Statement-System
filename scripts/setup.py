#!/usr/bin/env python3
"""
Database initialization script for commission statement system.
"""

import os
import sys
from pathlib import Path

# Add backend directory to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from models.database import engine, Base
from models.models import *
import logging

def init_database():
    """Initialize database with all tables."""
    try:
        print("🗄️ Creating database tables...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        print("✅ Database tables created successfully!")
        print("\n📋 Created tables:")
        for table_name in Base.metadata.tables.keys():
            print(f"   - {table_name}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating database: {str(e)}")
        return False

def create_demo_data():
    """Create some demo data for testing."""
    try:
        from sqlalchemy.orm import sessionmaker
        from models.models import User
        from utils.auth import get_password_hash
        import uuid
        
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # Create demo user
        demo_user = User(
            id=str(uuid.uuid4()),
            username="demo",
            email="demo@example.com",
            hashed_password=get_password_hash("demo123"),
            is_active=True
        )
        
        # Check if demo user already exists
        existing = session.query(User).filter(User.username == "demo").first()
        if not existing:
            session.add(demo_user)
            session.commit()
            print("👤 Created demo user (username: demo, password: demo123)")
        else:
            print("👤 Demo user already exists")
        
        session.close()
        return True
        
    except Exception as e:
        print(f"⚠️ Error creating demo data: {str(e)}")
        return False

def main():
    print("🚀 Commission Statement System - Database Setup")
    print("=" * 50)
    
    # Check if .env exists
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️ .env file not found. Copying from .env.example...")
        example_file = Path(".env.example")
        if example_file.exists():
            import shutil
            shutil.copy(example_file, env_file)
            print("✅ .env file created. Please edit it with your configuration.")
        else:
            print("❌ .env.example file not found!")
            return False
    
    # Initialize database
    if not init_database():
        return False
    
    # Create demo data
    if not create_demo_data():
        print("⚠️ Could not create demo data, but database is ready")
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Edit .env file with your API keys")
    print("2. Start the backend: cd backend && python main.py")
    print("3. Start the frontend: cd frontend && npm install && npm start")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)