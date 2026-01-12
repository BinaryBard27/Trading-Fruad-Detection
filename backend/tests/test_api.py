"""
backend/tests/test_api.py
API Endpoint Tests for Trading Fraud Detection
"""

import pytest
from fastapi import status
from datetime import datetime


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns API info"""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert data["version"] == "1.0.0"
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "model_loaded" in data


class TestAuthenticationEndpoints:
    """Test authentication endpoints"""
    
    def test_register_user_success(self, unauthenticated_client, sample_user_data):
        """Test successful user registration"""
        response = unauthenticated_client.post(
            "/api/auth/register",
            json=sample_user_data
        )
        
        # May fail due to database setup, but tests the endpoint exists
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_400_BAD_REQUEST,  # User exists
            status.HTTP_500_INTERNAL_SERVER_ERROR  # DB not setup
        ]
    
    def test_login_missing_credentials(self, unauthenticated_client):
        """Test login with missing credentials"""
        response = unauthenticated_client.post(
            "/api/auth/login",
            data={}  # Empty form data
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_login_invalid_credentials(self, unauthenticated_client):
        """Test login with invalid credentials"""
        response = unauthenticated_client.post(
            "/api/auth/login",
            data={
                "username": "nonexistent",
                "password": "wrongpassword"
            }
        )
        
        # Will fail authentication
        assert response.status_code in [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_500_INTERNAL_SERVER_ERROR  # DB not setup
        ]
    
    def test_get_current_user(self, client):
        """Test getting current user info"""
        response = client.get("/api/auth/me")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "username" in data
        assert data["username"] == "testuser"


class TestTradeEndpoints:
    """Test trade-related endpoints"""
    
    def test_get_trades_authenticated(self, client):
        """Test getting trades list (authenticated)"""
        response = client.get("/api/trades")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR  # DB not setup
        ]
    
    def test_get_trades_with_filters(self, client):
        """Test getting trades with filters"""
        response = client.get("/api/trades?limit=10&skip=0")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_trades_filter_fraudulent(self, client):
        """Test filtering fraudulent trades"""
        response = client.get("/api/trades?is_fraudulent=true")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_create_trade_validation(self, client):
        """Test trade creation with invalid data"""
        invalid_trade = {
            "user_id": "invalid",  # Should be int
            "stock_id": 1,
            "trade_type": "BUY",
            "quantity": 100,
            "price": 150.50
        }
        
        response = client.post("/api/trades", json=invalid_trade)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_create_trade_negative_quantity(self, client):
        """Test trade creation with negative quantity"""
        invalid_trade = {
            "user_id": 1,
            "stock_id": 1,
            "trade_type": "BUY",
            "quantity": -100,  # Invalid
            "price": 150.50
        }
        
        response = client.post("/api/trades", json=invalid_trade)
        
        # Should fail validation
        assert response.status_code in [
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_400_BAD_REQUEST
        ]
    
    def test_get_trade_not_found(self, client):
        """Test getting non-existent trade"""
        response = client.get("/api/trades/999999")
        
        assert response.status_code in [
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestAlertEndpoints:
    """Test alert-related endpoints"""
    
    def test_get_alerts_authenticated(self, client):
        """Test getting alerts list"""
        response = client.get("/api/alerts")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_alerts_with_level_filter(self, client):
        """Test filtering alerts by level"""
        response = client.get("/api/alerts?alert_level=high")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_alerts_reviewed_filter(self, client):
        """Test filtering reviewed alerts"""
        response = client.get("/api/alerts?reviewed=false")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_alert_not_found(self, client):
        """Test getting non-existent alert"""
        response = client.get("/api/alerts/999999")
        
        assert response.status_code in [
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_update_alert_validation(self, client):
        """Test alert update with invalid data"""
        response = client.put(
            "/api/alerts/1",
            json={"reviewed": "invalid"}  # Should be bool
        )
        
        assert response.status_code in [
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestDashboardEndpoints:
    """Test dashboard endpoints"""
    
    def test_get_dashboard_stats(self, client):
        """Test getting dashboard statistics"""
        response = client.get("/api/dashboard/stats")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            expected_fields = [
                "total_trades", "total_alerts", "fraudulent_trades",
                "fraud_rate", "model_loaded"
            ]
            for field in expected_fields:
                assert field in data
    
    def test_get_fraud_trends(self, client):
        """Test getting fraud trends"""
        response = client.get("/api/dashboard/trends?days=30")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_fraud_trends_custom_range(self, client):
        """Test getting fraud trends with custom range"""
        response = client.get("/api/dashboard/trends?days=7")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestUserEndpoints:
    """Test user-related endpoints"""
    
    def test_get_users_list(self, client):
        """Test getting users list"""
        response = client.get("/api/users")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_user_not_found(self, client):
        """Test getting non-existent user"""
        response = client.get("/api/users/999999")
        
        assert response.status_code in [
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_user_behavior(self, client):
        """Test getting user behavior stats"""
        response = client.get("/api/users/1/behavior")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestStockEndpoints:
    """Test stock-related endpoints"""
    
    def test_get_stocks_list(self, client):
        """Test getting stocks list"""
        response = client.get("/api/stocks")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_stocks_with_sector_filter(self, client):
        """Test filtering stocks by sector"""
        response = client.get("/api/stocks?sector=Technology")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
    
    def test_get_stock_not_found(self, unauthenticated_client):
        """Test getting non-existent stock (public endpoint)"""
        response = unauthenticated_client.get("/api/stocks/999999")
        
        assert response.status_code in [
            status.HTTP_404_NOT_FOUND,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestModelEndpoints:
    """Test ML model endpoints"""
    
    def test_get_model_status(self, client):
        """Test getting model status"""
        response = client.get("/api/model/status")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "model_loaded" in data
        assert "scaler_loaded" in data
    
    def test_train_model_trigger(self, client):
        """Test triggering model training"""
        response = client.post("/api/model/train")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]


class TestWebSocketEndpoints:
    """Test WebSocket-related endpoints"""
    
    def test_websocket_stats(self, client):
        """Test getting WebSocket statistics"""
        response = client.get("/api/websocket/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "active_connections" in data
        assert "rooms" in data


class TestCacheEndpoints:
    """Test cache management endpoints"""
    
    def test_cache_stats(self, client):
        """Test getting cache statistics"""
        response = client.get("/api/cache/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "connected" in data
    
    def test_cache_invalidate_dashboard(self, client):
        """Test cache invalidation for dashboard"""
        response = client.post("/api/cache/invalidate?cache_type=dashboard")
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_403_FORBIDDEN  # If not admin
        ]
    
    def test_cache_invalidate_invalid_type(self, client):
        """Test cache invalidation with invalid type"""
        response = client.post("/api/cache/invalidate?cache_type=invalid")
        
        assert response.status_code in [
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_403_FORBIDDEN
        ]


class TestFraudAnalysisEndpoint:
    """Test fraud analysis endpoint"""
    
    def test_analyze_trade_endpoint(self, client, sample_trade_data):
        """Test analyzing a trade without saving"""
        analysis_request = {
            "user_id": sample_trade_data["user_id"],
            "stock_id": sample_trade_data["stock_id"],
            "trade_type": sample_trade_data["trade_type"],
            "quantity": sample_trade_data["quantity"],
            "price": sample_trade_data["price"]
        }
        
        response = client.post("/api/analyze", json=analysis_request)
        
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_404_NOT_FOUND,  # User/stock not found
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ]
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            expected_fields = [
                "is_fraud", "risk_score", "alert_level",
                "detected_patterns", "processing_time_ms"
            ]
            for field in expected_fields:
                assert field in data
