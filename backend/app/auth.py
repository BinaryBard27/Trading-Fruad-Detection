"""
backend/app/auth.py
JWT Authentication and Authorization
"""

import os
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import text
from dotenv import load_dotenv

from app.database import get_db
from app.schemas import TokenData, User

load_dotenv()

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-this-in-production-please-use-random-string")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash using bcrypt directly"""
    try:
        password_bytes = plain_password.encode('utf-8')
        hash_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt directly"""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return encoded_jwt


def decode_access_token(token: str) -> Optional[TokenData]:
    """Decode JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        
        if username is None:
            return None
        
        return TokenData(username=username, role=role)
    
    except JWTError:
        return None


def authenticate_user(db: Session, username: str, password: str):
    """Authenticate user credentials"""
    query = text("""
        SELECT user_id, username, email, password_hash, role, 
               typical_order_size, typical_daily_trades, risk_profile, 
               is_active, account_created_at
        FROM users 
        WHERE username = :username AND is_active = true
    """)
    
    result = db.execute(query, {"username": username})
    user_row = result.fetchone()
    
    if not user_row:
        return None
    
    # Check password
    if not user_row[3]:  # password_hash
        return None
    
    if not verify_password(password, user_row[3]):
        return None
    
    # Return user data
    return {
        "user_id": user_row[0],
        "username": user_row[1],
        "email": user_row[2],
        "role": user_row[4],
        "typical_order_size": float(user_row[5]),
        "typical_daily_trades": user_row[6],
        "risk_profile": user_row[7],
        "is_active": user_row[8],
        "account_created_at": user_row[9]
    }


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> dict:
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token_data = decode_access_token(token)
    
    if token_data is None or token_data.username is None:
        raise credentials_exception
    
    # Get user from database
    query = text("""
        SELECT user_id, username, email, role, 
               typical_order_size, typical_daily_trades, risk_profile, 
               is_active, account_created_at
        FROM users 
        WHERE username = :username AND is_active = true
    """)
    
    result = db.execute(query, {"username": token_data.username})
    user_row = result.fetchone()
    
    if user_row is None:
        raise credentials_exception
    
    return {
        "user_id": user_row[0],
        "username": user_row[1],
        "email": user_row[2],
        "role": user_row[3],
        "typical_order_size": float(user_row[4]),
        "typical_daily_trades": user_row[5],
        "risk_profile": user_row[6],
        "is_active": user_row[7],
        "account_created_at": user_row[8]
    }


async def get_current_active_user(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get current active user"""
    if not current_user["is_active"]:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


def require_role(required_role: str):
    """Dependency to check user role"""
    async def role_checker(current_user: dict = Depends(get_current_active_user)):
        user_role = current_user["role"]
        
        # Admin has access to everything
        if user_role == "admin":
            return current_user
        
        # Check specific role
        if user_role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_role}"
            )
        
        return current_user
    
    return role_checker


# Role-specific dependencies
require_admin = require_role("admin")
require_analyst = require_role("analyst")
