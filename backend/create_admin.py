"""
Create admin user for TradeSentinel
Run this script to create the admin user for login
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bcrypt
from sqlalchemy import text
from app.database import engine


def hash_password(password: str) -> str:
    """Hash a password using bcrypt directly"""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def create_admin_user():
    """Create admin user with hashed password"""
    
    username = "admin"
    password = "admin123"
    email = "admin@tradesentinel.com"
    
    # Hash the password
    password_hash = hash_password(password)
    
    print("=" * 50)
    print("🔐 CREATING ADMIN USER")
    print("=" * 50)
    print(f"  Username: {username}")
    print(f"  Password: {password}")
    print(f"  Email: {email}")
    print()
    
    try:
        with engine.connect() as conn:
            # Check if admin user exists
            result = conn.execute(text("SELECT user_id FROM users WHERE username = :username"), 
                                  {"username": username})
            existing = result.fetchone()
            
            if existing:
                # Update existing admin user password
                conn.execute(text("""
                    UPDATE users 
                    SET password_hash = :password_hash, 
                        email = :email,
                        role = 'admin',
                        is_active = true
                    WHERE username = :username
                """), {
                    "username": username,
                    "password_hash": password_hash,
                    "email": email
                })
                conn.commit()
                print(f"  ✅ Updated existing admin user (ID: {existing[0]})")
            else:
                # Create new admin user
                conn.execute(text("""
                    INSERT INTO users (
                        username, email, password_hash, role, 
                        typical_order_size, typical_daily_trades, 
                        risk_profile, is_active, account_created_at
                    ) VALUES (
                        :username, :email, :password_hash, 'admin',
                        10000.00, 10, 'low', true, NOW()
                    )
                """), {
                    "username": username,
                    "email": email,
                    "password_hash": password_hash
                })
                conn.commit()
                print("  ✅ Created new admin user!")
            
        print()
        print("=" * 50)
        print("🎉 ADMIN USER READY!")
        print("=" * 50)
        print(f"  Login with: {username} / {password}")
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    create_admin_user()
