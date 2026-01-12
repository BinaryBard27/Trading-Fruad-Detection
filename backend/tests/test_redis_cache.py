"""
backend/tests/test_redis_cache.py
Unit Tests for Redis Caching Module
"""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestRedisCache:
    """Test Redis caching functionality"""
    
    @pytest.fixture
    def cache(self):
        from app.redis_cache import RedisCache
        return RedisCache(redis_url="redis://localhost:6379")
    
    def test_cache_initialization(self, cache):
        assert cache.redis_url is not None
        assert 'prediction' in cache.ttl
        assert 'dashboard_stats' in cache.ttl
    
    def test_generate_key_simple(self, cache):
        key = cache._generate_key("test:", "arg1", "arg2")
        assert key.startswith("test:")
    
    def test_prediction_key_generation(self, cache):
        key1 = cache.get_prediction_key(1, 2, "BUY", 100, 150.50)
        key2 = cache.get_prediction_key(1, 2, "BUY", 100, 150.50)
        assert key1 == key2

    def test_cache_get_without_connection(self, cache):
        cache._client = None
        result = cache.get("test_key")
        assert result is None

    def test_cache_set_without_connection(self, cache):
        cache._client = None
        result = cache.set("key", "value")
        assert result == False

    def test_is_connected_property(self, cache):
        cache._client = None
        assert cache.is_connected == False
