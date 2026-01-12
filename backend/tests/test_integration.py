"""
backend/tests/test_integration.py
Integration Tests - Complete System Flow Tests

These tests require a running database with test data.
Run with: pytest tests/test_integration.py -v -m integration
"""

import pytest
import requests
import time
from datetime import datetime

# Test configuration
BASE_URL = "http://localhost:8000"
FRONTEND_URL = "http://localhost:3000"

# Test credentials
TEST_ADMIN = {"username": "admin", "password": "admin123"}


class TestCompleteSystemFlow:
    """
    Integration tests for complete system flows.
    Requires the backend server to be running.
    """
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create a requests session for tests"""
        return requests.Session()
    
    @pytest.fixture(scope="class")
    def auth_token(self, session):
        """Login and get authentication token"""
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            data={
                "username": TEST_ADMIN["username"],
                "password": TEST_ADMIN["password"]
            }
        )
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            return token
        else:
            pytest.skip(f"Could not login: {response.status_code} - {response.text}")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        """Get authorization headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    # ==================== FLOW 1: USER LOGIN ====================
    
    @pytest.mark.integration
    def test_1_user_login(self, session):
        """
        Flow 1: User login (username: admin, password: admin123)
        """
        print("\n📋 Testing User Login Flow...")
        
        # Test login endpoint
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            data={
                "username": TEST_ADMIN["username"],
                "password": TEST_ADMIN["password"]
            }
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Login failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "No access token in response"
        assert data["token_type"] == "bearer", "Wrong token type"
        
        print("   ✅ Login successful!")
        print(f"   Token: {data['access_token'][:20]}...")
        
        return data["access_token"]
    
    @pytest.mark.integration
    def test_1b_get_current_user(self, session, auth_headers):
        """
        Flow 1b: Verify logged-in user info
        """
        print("\n📋 Testing Get Current User...")
        
        response = session.get(
            f"{BASE_URL}/api/auth/me",
            headers=auth_headers
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Failed to get user: {response.text}"
        
        data = response.json()
        assert "username" in data
        assert data["username"] == TEST_ADMIN["username"]
        
        print(f"   ✅ User verified: {data['username']}")
        print(f"   Role: {data.get('role', 'N/A')}")
    
    # ==================== FLOW 2: CREATE A TRADE ====================
    
    @pytest.mark.integration
    def test_2_create_trade(self, session, auth_headers):
        """
        Flow 2: Create a trade
        """
        print("\n📋 Testing Create Trade Flow...")
        
        # First, get available stocks
        stocks_response = session.get(f"{BASE_URL}/api/stocks")
        if stocks_response.status_code == 200 and stocks_response.json():
            stock = stocks_response.json()[0]
            stock_id = stock["stock_id"]
            print(f"   Using stock: {stock['symbol']} (ID: {stock_id})")
        else:
            stock_id = 1
            print(f"   Using default stock_id: {stock_id}")
        
        # Get users to find a valid user_id
        users_response = session.get(
            f"{BASE_URL}/api/users",
            headers=auth_headers
        )
        if users_response.status_code == 200 and users_response.json():
            user = users_response.json()[0]
            user_id = user["user_id"]
            print(f"   Using user: {user['username']} (ID: {user_id})")
        else:
            user_id = 1
            print(f"   Using default user_id: {user_id}")
        
        # Create trade
        trade_data = {
            "user_id": user_id,
            "stock_id": stock_id,
            "trade_type": "BUY",
            "quantity": 100,
            "price": 150.50
        }
        
        response = session.post(
            f"{BASE_URL}/api/trades",
            json=trade_data,
            headers=auth_headers
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Trade creation failed: {response.text}"
        
        data = response.json()
        assert "trade_id" in data, "No trade_id in response"
        assert "risk_score" in data, "No risk_score in response"
        assert "is_fraud" in data, "No is_fraud in response"
        
        print(f"   ✅ Trade created successfully!")
        print(f"   Trade ID: {data['trade_id']}")
        print(f"   Risk Score: {data['risk_score']}")
        print(f"   Is Fraud: {data['is_fraud']}")
        print(f"   Alert Level: {data.get('alert_level', 'N/A')}")
        
        return data["trade_id"]
    
    # ==================== FLOW 3: VIEW FRAUD ALERTS ====================
    
    @pytest.mark.integration
    def test_3_view_fraud_alerts(self, session, auth_headers):
        """
        Flow 3: View fraud alerts
        """
        print("\n📋 Testing View Fraud Alerts Flow...")
        
        response = session.get(
            f"{BASE_URL}/api/alerts",
            headers=auth_headers
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Failed to get alerts: {response.text}"
        
        alerts = response.json()
        print(f"   ✅ Retrieved {len(alerts)} alerts")
        
        if alerts:
            # Show first few alerts
            for i, alert in enumerate(alerts[:3]):
                print(f"\n   Alert #{i+1}:")
                print(f"     - Alert ID: {alert.get('alert_id')}")
                print(f"     - Trade ID: {alert.get('trade_id')}")
                print(f"     - Risk Score: {alert.get('risk_score')}")
                print(f"     - Level: {alert.get('alert_level')}")
                print(f"     - Reviewed: {alert.get('reviewed')}")
        else:
            print("   ℹ️ No alerts found (this is okay if no fraud detected)")
        
        # Test filtering by level
        response_high = session.get(
            f"{BASE_URL}/api/alerts?alert_level=high",
            headers=auth_headers
        )
        if response_high.status_code == 200:
            high_alerts = response_high.json()
            print(f"\n   High severity alerts: {len(high_alerts)}")
        
        return alerts
    
    # ==================== FLOW 4: CHECK DASHBOARD STATS ====================
    
    @pytest.mark.integration
    def test_4_check_dashboard_stats(self, session, auth_headers):
        """
        Flow 4: Check dashboard stats
        """
        print("\n📋 Testing Dashboard Stats Flow...")
        
        response = session.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers=auth_headers
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Failed to get stats: {response.text}"
        
        stats = response.json()
        
        # Verify expected fields
        expected_fields = [
            "total_trades", "total_alerts", "fraudulent_trades",
            "fraud_rate", "model_loaded"
        ]
        
        for field in expected_fields:
            assert field in stats, f"Missing field: {field}"
        
        print("   ✅ Dashboard stats retrieved!")
        print(f"\n   📊 Statistics:")
        print(f"     - Total Trades: {stats.get('total_trades', 0)}")
        print(f"     - Total Alerts: {stats.get('total_alerts', 0)}")
        print(f"     - Fraudulent Trades: {stats.get('fraudulent_trades', 0)}")
        print(f"     - Fraud Rate: {stats.get('fraud_rate', 0)}%")
        print(f"     - Avg Risk Score: {stats.get('avg_risk_score', 0)}")
        print(f"     - Model Loaded: {stats.get('model_loaded', False)}")
        
        # Check alerts by level
        alerts_by_level = stats.get('alerts_by_level', {})
        if alerts_by_level:
            print(f"\n   Alerts by Level:")
            for level, count in alerts_by_level.items():
                print(f"     - {level}: {count}")
        
        return stats
    
    # ==================== FLOW 5: ANALYZE TRADE WITHOUT SAVING ====================
    
    @pytest.mark.integration
    def test_5_analyze_trade_without_saving(self, session, auth_headers):
        """
        Flow 5: Analyze a trade without saving
        """
        print("\n📋 Testing Analyze Trade (No Save) Flow...")
        
        # Get valid user and stock IDs
        stocks_response = session.get(f"{BASE_URL}/api/stocks")
        stock_id = stocks_response.json()[0]["stock_id"] if stocks_response.status_code == 200 and stocks_response.json() else 1
        
        users_response = session.get(f"{BASE_URL}/api/users", headers=auth_headers)
        user_id = users_response.json()[0]["user_id"] if users_response.status_code == 200 and users_response.json() else 1
        
        # Analyze a normal trade
        analysis_request = {
            "user_id": user_id,
            "stock_id": stock_id,
            "trade_type": "BUY",
            "quantity": 100,
            "price": 150.50
        }
        
        print(f"   Analyzing normal trade...")
        response = session.post(
            f"{BASE_URL}/api/analyze",
            json=analysis_request,
            headers=auth_headers
        )
        
        print(f"   Status: {response.status_code}")
        
        assert response.status_code == 200, f"Analysis failed: {response.text}"
        
        data = response.json()
        
        # trade_id should be None since we're not saving
        assert data.get("trade_id") is None, "Trade should NOT be saved"
        assert "risk_score" in data
        assert "is_fraud" in data
        assert "processing_time_ms" in data
        
        print("   ✅ Trade analyzed without saving!")
        print(f"\n   📊 Analysis Result:")
        print(f"     - Trade ID: {data.get('trade_id')} (None = not saved)")
        print(f"     - Is Fraud: {data['is_fraud']}")
        print(f"     - Risk Score: {data['risk_score']}")
        print(f"     - Alert Level: {data.get('alert_level')}")
        print(f"     - Processing Time: {data.get('processing_time_ms', 0):.2f}ms")
        
        patterns = data.get('detected_patterns', {})
        if patterns:
            print(f"\n   Detected Patterns:")
            for pattern, detected in patterns.items():
                status = "⚠️" if detected else "✅"
                print(f"     {status} {pattern}: {detected}")
        
        # Test with suspicious trade (high volume)
        print(f"\n   Analyzing suspicious trade (high volume)...")
        suspicious_trade = {
            "user_id": user_id,
            "stock_id": stock_id,
            "trade_type": "BUY",
            "quantity": 100000,  # Very high quantity
            "price": 150.50
        }
        
        response2 = session.post(
            f"{BASE_URL}/api/analyze",
            json=suspicious_trade,
            headers=auth_headers
        )
        
        if response2.status_code == 200:
            data2 = response2.json()
            print(f"     - Risk Score: {data2['risk_score']} (should be higher)")
            print(f"     - Is Fraud: {data2['is_fraud']}")
        
        return data


class TestHealthAndStatus:
    """Test health and status endpoints"""
    
    @pytest.mark.integration
    def test_health_check(self):
        """Test health endpoint"""
        print("\n📋 Testing Health Check...")
        
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=5)
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ API is healthy!")
                print(f"     - Status: {data.get('status')}")
                print(f"     - Database: {data.get('database')}")
                print(f"     - Model Loaded: {data.get('model_loaded')}")
            else:
                print(f"   ⚠️ API returned: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            pytest.skip("Backend server is not running")
    
    @pytest.mark.integration
    def test_websocket_stats(self):
        """Test WebSocket stats endpoint"""
        print("\n📋 Testing WebSocket Stats...")
        
        # Need to login first
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            data=TEST_ADMIN
        )
        
        if login_response.status_code != 200:
            pytest.skip("Could not login")
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(
            f"{BASE_URL}/api/websocket/stats",
            headers=headers
        )
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ WebSocket stats retrieved!")
            print(f"     - Active Connections: {data.get('active_connections', 0)}")
            print(f"     - Messages Sent: {data.get('messages_sent', 0)}")
            print(f"     - Alerts Broadcast: {data.get('alerts_broadcast', 0)}")
    
    @pytest.mark.integration
    def test_cache_stats(self):
        """Test Cache stats endpoint"""
        print("\n📋 Testing Cache Stats...")
        
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            data=TEST_ADMIN
        )
        
        if login_response.status_code != 200:
            pytest.skip("Could not login")
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(
            f"{BASE_URL}/api/cache/stats",
            headers=headers
        )
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Cache stats retrieved!")
            print(f"     - Connected: {data.get('connected', False)}")


# ==================== RUN INFO ====================

if __name__ == "__main__":
    print("""
========================================
  Integration Test Runner
========================================

Before running these tests:
1. Start the backend: start_backend.bat
2. Ensure database has test data
3. Create admin user if needed:
   cd backend && python create_admin.py

Run tests with:
  pytest tests/test_integration.py -v -m integration

Or run this file directly:
  python tests/test_integration.py
========================================
    """)
    
    pytest.main([__file__, "-v", "-m", "integration", "-s"])
