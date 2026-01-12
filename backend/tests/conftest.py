"""
backend/tests/conftest.py
Pytest Configuration and Fixtures for Trading Fraud Detection Tests
"""

import pytest
import os
import sys
from datetime import datetime, timedelta
from typing import Generator, Dict
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app
from app.database import get_db
from app.auth import get_current_active_user, create_access_token


# ==================== DATABASE FIXTURES ====================

# Use SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


def override_get_db():
    """Override database dependency"""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


# ==================== AUTHENTICATION FIXTURES ====================

@pytest.fixture
def mock_user() -> Dict:
    """Mock authenticated user for testing"""
    return {
        "user_id": 1,
        "username": "testuser",
        "email": "test@example.com",
        "role": "admin",
        "is_active": True
    }


@pytest.fixture
def mock_trader_user() -> Dict:
    """Mock trader user for testing"""
    return {
        "user_id": 2,
        "username": "trader1",
        "email": "trader@example.com",
        "role": "trader",
        "is_active": True
    }


@pytest.fixture
def auth_token(mock_user) -> str:
    """Generate a valid JWT token for testing"""
    return create_access_token(
        data={"sub": mock_user["username"], "role": mock_user["role"]},
        expires_delta=timedelta(minutes=30)
    )


@pytest.fixture
def auth_headers(auth_token) -> Dict[str, str]:
    """Generate authorization headers for testing"""
    return {"Authorization": f"Bearer {auth_token}"}


# ==================== TEST CLIENT FIXTURES ====================

@pytest.fixture(scope="function")
def client(mock_user) -> Generator[TestClient, None, None]:
    """Create test client with authentication override"""
    
    def override_auth():
        return mock_user
    
    app.dependency_overrides[get_current_active_user] = override_auth
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def unauthenticated_client() -> Generator[TestClient, None, None]:
    """Create test client without authentication"""
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


# ==================== SAMPLE DATA FIXTURES ====================

@pytest.fixture
def sample_trade_data() -> Dict:
    """Sample trade data for testing"""
    return {
        "user_id": 1,
        "stock_id": 1,
        "trade_type": "BUY",
        "quantity": 100,
        "price": 150.50
    }


@pytest.fixture
def sample_fraud_trade_data() -> Dict:
    """Sample fraudulent trade data for testing"""
    return {
        "user_id": 1,
        "stock_id": 1,
        "trade_type": "BUY",
        "quantity": 100000,  # Unusually high quantity
        "price": 150.50
    }


@pytest.fixture
def sample_user_data() -> Dict:
    """Sample user registration data"""
    return {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "SecurePass123!",
        "role": "trader"
    }


@pytest.fixture
def sample_alert_data() -> Dict:
    """Sample alert data"""
    return {
        "alert_id": 1,
        "trade_id": 1,
        "risk_score": 75.5,
        "detected_patterns": {
            "wash_trading": False,
            "volume_spike": True,
            "unusual_timing": False,
            "rapid_trading": False
        },
        "alert_level": "high",
        "created_at": datetime.now().isoformat()
    }


# ==================== MOCK FIXTURES ====================

@pytest.fixture
def mock_fraud_detector():
    """Mock fraud detector for testing"""
    with patch('app.main.fraud_detector') as mock:
        mock.model = MagicMock()
        mock.scaler = MagicMock()
        mock.predict_fraud.return_value = {
            'is_fraud': False,
            'risk_score': 25.0,
            'ml_score': 0.2,
            'alert_level': 'low',
            'detected_patterns': {
                'wash_trading': False,
                'volume_spike': False,
                'unusual_timing': False,
                'rapid_trading': False
            },
            'explanation': 'No suspicious patterns detected'
        }
        yield mock


@pytest.fixture
def mock_redis_cache():
    """Mock Redis cache for testing"""
    with patch('app.main.redis_cache') as mock:
        mock.is_connected = False
        mock.get_cached_prediction.return_value = None
        mock.cache_prediction.return_value = True
        yield mock


@pytest.fixture
def mock_ws_manager():
    """Mock WebSocket manager for testing"""
    with patch('app.main.ws_manager') as mock:
        mock.broadcast_alert = MagicMock()
        mock.get_stats.return_value = {
            'active_connections': 0,
            'rooms': {'alerts': 0, 'dashboard': 0, 'trades': 0, 'admin': 0},
            'unique_users': 0,
            'total_connections': 0,
            'messages_sent': 0,
            'alerts_broadcast': 0
        }
        yield mock


# ==================== UTILITY FUNCTIONS ====================

def create_test_user(db_session, username="testuser", role="trader"):
    """Helper to create a test user in database"""
    from app.auth import get_password_hash
    from sqlalchemy import text
    
    hashed_password = get_password_hash("testpassword123")
    
    db_session.execute(text("""
        INSERT INTO users (username, email, password_hash, role, is_active)
        VALUES (:username, :email, :password_hash, :role, true)
    """), {
        "username": username,
        "email": f"{username}@test.com",
        "password_hash": hashed_password,
        "role": role
    })
    db_session.commit()


def create_test_stock(db_session, symbol="TEST", price=100.0):
    """Helper to create a test stock in database"""
    from sqlalchemy import text
    
    db_session.execute(text("""
        INSERT INTO stocks (symbol, company_name, sector, current_price)
        VALUES (:symbol, :company_name, :sector, :price)
    """), {
        "symbol": symbol,
        "company_name": f"{symbol} Corporation",
        "sector": "Technology",
        "price": price
    })
    db_session.commit()
