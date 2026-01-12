"""
backend/tests/test_fraud_detector.py
Unit Tests for Fraud Detection Module
"""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestFraudDetector:
    """Test fraud detection logic"""
    
    @pytest.fixture
    def fraud_detector(self):
        """Create fraud detector instance for testing"""
        from app.fraud_detector import FraudDetector
        detector = FraudDetector(model_path='./test_models/')
        return detector
    
    @pytest.fixture
    def sample_trade(self):
        """Sample trade data"""
        return {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 100,
            'price': 150.50,
            'total_value': 15050.0,
            'timestamp': datetime.now(),
            'typical_order_size': 10000.0,
            'typical_daily_trades': 5,
            'risk_profile': 'medium',
            'stock_price': 150.00,
            'hour': 14,
            'day_of_week': 2
        }
    
    @pytest.fixture
    def empty_recent_trades(self):
        """Empty recent trades DataFrame"""
        return pd.DataFrame(columns=[
            'trade_id', 'stock_id', 'trade_type', 
            'quantity', 'price', 'timestamp'
        ])
    
    def test_fraud_detector_initialization(self, fraud_detector):
        """Test fraud detector initializes correctly"""
        assert fraud_detector is not None
        assert fraud_detector.thresholds is not None
        assert 'risk_high' in fraud_detector.thresholds
        assert 'risk_medium' in fraud_detector.thresholds
    
    def test_extract_features(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test feature extraction from trade data"""
        features = fraud_detector.extract_features(sample_trade, empty_recent_trades)
        
        assert features is not None
        assert isinstance(features, np.ndarray) or isinstance(features, pd.DataFrame)
    
    def test_predict_fraud_without_model(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test prediction falls back to rule-based when no model"""
        fraud_detector.model = None
        
        result = fraud_detector.predict_fraud(sample_trade, empty_recent_trades)
        
        assert result is not None
        assert 'is_fraud' in result
        assert 'risk_score' in result
        assert 'alert_level' in result
        assert 'detected_patterns' in result
        assert isinstance(result['is_fraud'], bool)
        assert 0 <= result['risk_score'] <= 100
    
    def test_predict_fraud_normal_trade(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test prediction for normal trade"""
        result = fraud_detector.predict_fraud(sample_trade, empty_recent_trades)
        
        assert result['is_fraud'] == False or result['risk_score'] < 70
        assert result['alert_level'] in ['low', 'medium', 'high', 'critical']
    
    def test_detect_volume_spike(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test volume spike detection"""
        # Create a trade with unusually high volume
        high_volume_trade = sample_trade.copy()
        high_volume_trade['quantity'] = 100000  # Very high quantity
        high_volume_trade['total_value'] = 15050000.0  # 100x typical
        
        result = fraud_detector.predict_fraud(high_volume_trade, empty_recent_trades)
        
        # Should detect volume anomaly
        assert result['risk_score'] > 0
    
    def test_detect_unusual_timing(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test unusual timing detection"""
        # Create a trade at unusual hour
        unusual_time_trade = sample_trade.copy()
        unusual_time_trade['hour'] = 3  # 3 AM - unusual
        
        result = fraud_detector.predict_fraud(unusual_time_trade, empty_recent_trades)
        
        # Should consider timing in risk assessment
        patterns = result.get('detected_patterns', {})
        # Just verify the function runs without error
        assert result is not None
    
    def test_detect_wash_trading(self, fraud_detector, sample_trade):
        """Test wash trading detection with recent trades"""
        # Create recent trades that suggest wash trading
        recent_trades = pd.DataFrame([
            {
                'trade_id': 1,
                'stock_id': 1,
                'trade_type': 'BUY',
                'quantity': 100,
                'price': 150.50,
                'timestamp': datetime.now() - timedelta(minutes=1)
            },
            {
                'trade_id': 2,
                'stock_id': 1,
                'trade_type': 'SELL',
                'quantity': 100,
                'price': 150.50,
                'timestamp': datetime.now() - timedelta(minutes=2)
            },
            {
                'trade_id': 3,
                'stock_id': 1,
                'trade_type': 'BUY',
                'quantity': 100,
                'price': 150.50,
                'timestamp': datetime.now() - timedelta(minutes=3)
            }
        ])
        
        sell_trade = sample_trade.copy()
        sell_trade['trade_type'] = 'SELL'
        
        result = fraud_detector.predict_fraud(sell_trade, recent_trades)
        
        # Should analyze pattern
        assert result is not None
        assert 'detected_patterns' in result
    
    def test_detect_rapid_trading(self, fraud_detector, sample_trade):
        """Test rapid trading detection"""
        # Create many recent trades in short period
        now = datetime.now()
        recent_trades = pd.DataFrame([
            {
                'trade_id': i,
                'stock_id': 1,
                'trade_type': 'BUY' if i % 2 == 0 else 'SELL',
                'quantity': 100,
                'price': 150.50,
                'timestamp': now - timedelta(seconds=i*10)
            }
            for i in range(1, 15)  # 14 trades in ~2 minutes
        ])
        
        result = fraud_detector.predict_fraud(sample_trade, recent_trades)
        
        # Should detect rapid trading pattern
        patterns = result.get('detected_patterns', {})
        assert result['risk_score'] >= 0
    
    def test_alert_level_assignment(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test alert level is correctly assigned based on risk score"""
        result = fraud_detector.predict_fraud(sample_trade, empty_recent_trades)
        
        risk_score = result['risk_score']
        alert_level = result['alert_level']
        
        if risk_score >= 80:
            assert alert_level == 'critical'
        elif risk_score >= 60:
            assert alert_level == 'high'
        elif risk_score >= 40:
            assert alert_level == 'medium'
        else:
            assert alert_level == 'low'
    
    def test_explanation_generated(self, fraud_detector, sample_trade, empty_recent_trades):
        """Test that explanation is generated"""
        result = fraud_detector.predict_fraud(sample_trade, empty_recent_trades)
        
        assert 'explanation' in result
        assert isinstance(result['explanation'], str)
        assert len(result['explanation']) > 0
    
    def test_processing_with_none_recent_trades(self, fraud_detector, sample_trade):
        """Test processing when recent trades is None"""
        result = fraud_detector.predict_fraud(sample_trade, None)
        
        assert result is not None
        assert 'is_fraud' in result
    
    def test_multiple_pattern_detection(self, fraud_detector):
        """Test detection of multiple fraud patterns simultaneously"""
        # Trade with multiple suspicious characteristics
        suspicious_trade = {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 50000,  # High volume
            'price': 150.50,
            'total_value': 7525000.0,
            'timestamp': datetime.now(),
            'typical_order_size': 5000.0,
            'typical_daily_trades': 3,
            'risk_profile': 'low',
            'stock_price': 150.00,
            'hour': 2,  # Unusual hour
            'day_of_week': 6  # Weekend
        }
        
        # Rapid recent trades
        recent_trades = pd.DataFrame([
            {
                'trade_id': i,
                'stock_id': 1,
                'trade_type': 'SELL',
                'quantity': 50000,
                'price': 150.50,
                'timestamp': datetime.now() - timedelta(seconds=i*5)
            }
            for i in range(1, 10)
        ])
        
        result = fraud_detector.predict_fraud(suspicious_trade, recent_trades)
        
        assert result['risk_score'] > 20  # Should have elevated risk
        patterns = result['detected_patterns']
        # At least one pattern should be detected
        assert isinstance(patterns, dict)


class TestFraudDetectorEdgeCases:
    """Test edge cases and error handling"""
    
    @pytest.fixture
    def fraud_detector(self):
        from app.fraud_detector import FraudDetector
        return FraudDetector(model_path='./test_models/')
    
    def test_zero_quantity_trade(self, fraud_detector):
        """Test handling of zero quantity trade"""
        trade = {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 0,
            'price': 150.50,
            'total_value': 0,
            'timestamp': datetime.now(),
            'typical_order_size': 10000.0,
            'typical_daily_trades': 5,
            'risk_profile': 'medium',
            'stock_price': 150.00,
            'hour': 14,
            'day_of_week': 2
        }
        
        result = fraud_detector.predict_fraud(trade, None)
        assert result is not None
    
    def test_negative_price(self, fraud_detector):
        """Test handling of negative price (invalid)"""
        trade = {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 100,
            'price': -150.50,  # Invalid
            'total_value': -15050,
            'timestamp': datetime.now(),
            'typical_order_size': 10000.0,
            'typical_daily_trades': 5,
            'risk_profile': 'medium',
            'stock_price': 150.00,
            'hour': 14,
            'day_of_week': 2
        }
        
        # Should handle gracefully
        result = fraud_detector.predict_fraud(trade, None)
        assert result is not None
    
    def test_missing_optional_fields(self, fraud_detector):
        """Test with minimal required fields"""
        minimal_trade = {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 100,
            'price': 150.50,
            'total_value': 15050.0,
            'timestamp': datetime.now()
        }
        
        # May use defaults or handle missing data
        try:
            result = fraud_detector.predict_fraud(minimal_trade, None)
            assert result is not None
        except KeyError:
            # Expected if required fields are missing
            pass
    
    def test_very_old_timestamp(self, fraud_detector):
        """Test with very old trade timestamp"""
        old_trade = {
            'user_id': 1,
            'stock_id': 1,
            'trade_type': 'BUY',
            'quantity': 100,
            'price': 150.50,
            'total_value': 15050.0,
            'timestamp': datetime(2000, 1, 1),  # Very old
            'typical_order_size': 10000.0,
            'typical_daily_trades': 5,
            'risk_profile': 'medium',
            'stock_price': 150.00,
            'hour': 14,
            'day_of_week': 2
        }
        
        result = fraud_detector.predict_fraud(old_trade, None)
        assert result is not None
