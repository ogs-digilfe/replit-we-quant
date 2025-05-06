import os
import sys
import pytz
from datetime import datetime
from app import app, db
from models import User, ApiKey, FileMetadata, Passphrase, UserLog, BatchLog

def migrate_user_is_active():
    """Migrate is_active column to account_active"""
    print("Starting migration of is_active to account_active...")
    
    # Check if both columns exist
    with app.app_context():
        conn = db.engine.connect()
        inspector = db.inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('user')]
        
        if 'is_active' in columns and 'account_active' in columns:
            print("Both columns exist. Copying data from is_active to account_active...")
            
            # Copy data from is_active to account_active
            users = User.query.all()
            for user in users:
                # Access is_active directly as a column to bypass the property
                user.account_active = db.session.execute(
                    db.select(User.is_active).where(User.id == user.id)
                ).scalar_one()
            
            db.session.commit()
            print(f"Migration completed. Updated {len(users)} user records.")
            
            return True
        elif 'account_active' in columns and 'is_active' not in columns:
            print("Migration already complete (account_active exists, is_active doesn't).")
            return True
        elif 'is_active' in columns and 'account_active' not in columns:
            print("ERROR: account_active column does not exist. Run alembic migrations first.")
            return False
        else:
            print("ERROR: Neither column exists. Database schema doesn't match the model.")
            return False

def add_account_active_column():
    """Add account_active column to user table"""
    print("Adding account_active column...")
    
    with app.app_context():
        conn = db.engine.connect()
        inspector = db.inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('user')]
        
        if 'account_active' not in columns:
            conn.execute(db.text('ALTER TABLE "user" ADD COLUMN account_active BOOLEAN DEFAULT TRUE'))
            conn.commit()
            print("account_active column added.")
            return True
        else:
            print("account_active column already exists.")
            return True

if __name__ == "__main__":
    with app.app_context():
        # First add the new column if it doesn't exist
        if add_account_active_column():
            # Then migrate data
            if migrate_user_is_active():
                print("Migration completed successfully.")
            else:
                print("Migration failed.")
        else:
            print("Failed to add required column.")