"""
backend/app/redis_cache.py
Redis Caching Layer for Fraud Detection Predictions
"""

import json
import hashlib
from typing import Optional, Any, Dict
from datetime import datetime, timedelta
import redis
from functools import wraps
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    """Redis caching layer for fraud predictions and dashboard data"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or settings.redis_url
        self._client: Optional[redis.Redis] = None
        self._connected = False
        
        # Cache TTL settings (in seconds)
        self.ttl = {
            'prediction': 300,      # 5 minutes for individual predictions
            'dashboard_stats': 60,  # 1 minute for dashboard stats
            'user_behavior': 120,   # 2 minutes for user behavior
            'trends': 300,          # 5 minutes for trends data
            'stocks': 600,          # 10 minutes for stock list
            'alerts': 30,           # 30 seconds for alerts
        }
        
        # Cache key prefixes
        self.prefixes = {
            'prediction': 'fraud:pred:',
            'dashboard': 'fraud:dash:',
            'user': 'fraud:user:',
            'trends': 'fraud:trends:',
            'stocks': 'fraud:stocks:',
            'alerts': 'fraud:alerts:',
            'session': 'fraud:session:',
        }
    
    @property
    def client(self) -> Optional[redis.Redis]:
        """Lazy connection to Redis"""
        if self._client is None:
            try:
                self._client = redis.from_url(
                    self.redis_url,
                    decode_responses=True,
                    socket_timeout=5,
                    socket_connect_timeout=5,
                    retry_on_timeout=True
                )
                # Test connection
                self._client.ping()
                self._connected = True
                logger.info("✅ Redis connection established")
            except redis.ConnectionError as e:
                logger.warning(f"⚠️ Redis connection failed: {e}. Caching disabled.")
                self._client = None
                self._connected = False
            except Exception as e:
                logger.warning(f"⚠️ Redis error: {e}. Caching disabled.")
                self._client = None
                self._connected = False
        return self._client
    
    @property
    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        if self._client is None:
            return False
        try:
            self._client.ping()
            return True
        except:
            self._connected = False
            return False
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate a unique cache key based on arguments"""
        key_parts = [str(arg) for arg in args]
        key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items())])
        key_string = ":".join(key_parts)
        
        # Use MD5 hash for long keys
        if len(key_string) > 100:
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}{key_hash}"
        
        return f"{prefix}{key_string}"
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.client:
            return None
        
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
        except redis.RedisError as e:
            logger.warning(f"Redis GET error: {e}")
        except json.JSONDecodeError as e:
            logger.warning(f"JSON decode error: {e}")
        
        return None
    
    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """Set value in cache with TTL"""
        if not self.client:
            return False
        
        try:
            serialized = json.dumps(value, default=str)
            self.client.setex(key, ttl, serialized)
            return True
        except redis.RedisError as e:
            logger.warning(f"Redis SET error: {e}")
        except (TypeError, json.JSONEncodeError) as e:
            logger.warning(f"JSON encode error: {e}")
        
        return False
    
    def delete(self, key: str) -> bool:
        """Delete a key from cache"""
        if not self.client:
            return False
        
        try:
            self.client.delete(key)
            return True
        except redis.RedisError as e:
            logger.warning(f"Redis DELETE error: {e}")
        
        return False
    
    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern"""
        if not self.client:
            return 0
        
        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
        except redis.RedisError as e:
            logger.warning(f"Redis DELETE pattern error: {e}")
        
        return 0
    
    # ======================== PREDICTION CACHING ========================
    
    def get_prediction_key(self, user_id: int, stock_id: int, 
                           trade_type: str, quantity: int, price: float) -> str:
        """Generate cache key for a trade prediction"""
        return self._generate_key(
            self.prefixes['prediction'],
            user_id, stock_id, trade_type, quantity, round(price, 2)
        )
    
    def cache_prediction(self, trade_data: Dict, prediction: Dict) -> bool:
        """Cache a fraud prediction result"""
        key = self.get_prediction_key(
            trade_data['user_id'],
            trade_data['stock_id'],
            trade_data['trade_type'],
            trade_data['quantity'],
            trade_data['price']
        )
        
        cache_data = {
            'prediction': prediction,
            'cached_at': datetime.now().isoformat(),
            'trade_hash': hashlib.md5(
                json.dumps(trade_data, default=str, sort_keys=True).encode()
            ).hexdigest()
        }
        
        return self.set(key, cache_data, self.ttl['prediction'])
    
    def get_cached_prediction(self, trade_data: Dict) -> Optional[Dict]:
        """Get cached prediction if available"""
        key = self.get_prediction_key(
            trade_data['user_id'],
            trade_data['stock_id'],
            trade_data['trade_type'],
            trade_data['quantity'],
            trade_data['price']
        )
        
        cached = self.get(key)
        if cached:
            # Verify trade data hash matches
            current_hash = hashlib.md5(
                json.dumps(trade_data, default=str, sort_keys=True).encode()
            ).hexdigest()
            
            if cached.get('trade_hash') == current_hash:
                logger.debug(f"Cache HIT for prediction: {key}")
                return cached.get('prediction')
        
        logger.debug(f"Cache MISS for prediction: {key}")
        return None
    
    # ======================== DASHBOARD CACHING ========================
    
    def cache_dashboard_stats(self, stats: Dict) -> bool:
        """Cache dashboard statistics"""
        key = f"{self.prefixes['dashboard']}stats"
        return self.set(key, stats, self.ttl['dashboard_stats'])
    
    def get_cached_dashboard_stats(self) -> Optional[Dict]:
        """Get cached dashboard statistics"""
        return self.get(f"{self.prefixes['dashboard']}stats")
    
    def invalidate_dashboard(self) -> int:
        """Invalidate all dashboard cache"""
        return self.delete_pattern(f"{self.prefixes['dashboard']}*")
    
    # ======================== USER BEHAVIOR CACHING ========================
    
    def cache_user_behavior(self, user_id: int, behavior: Dict) -> bool:
        """Cache user behavior statistics"""
        key = f"{self.prefixes['user']}behavior:{user_id}"
        return self.set(key, behavior, self.ttl['user_behavior'])
    
    def get_cached_user_behavior(self, user_id: int) -> Optional[Dict]:
        """Get cached user behavior"""
        return self.get(f"{self.prefixes['user']}behavior:{user_id}")
    
    # ======================== TRENDS CACHING ========================
    
    def cache_trends(self, days: int, trends: list) -> bool:
        """Cache fraud trends data"""
        key = f"{self.prefixes['trends']}{days}d"
        return self.set(key, trends, self.ttl['trends'])
    
    def get_cached_trends(self, days: int) -> Optional[list]:
        """Get cached trends"""
        return self.get(f"{self.prefixes['trends']}{days}d")
    
    # ======================== ALERTS CACHING ========================
    
    def cache_recent_alerts(self, alerts: list) -> bool:
        """Cache recent alerts"""
        key = f"{self.prefixes['alerts']}recent"
        return self.set(key, alerts, self.ttl['alerts'])
    
    def get_cached_recent_alerts(self) -> Optional[list]:
        """Get cached recent alerts"""
        return self.get(f"{self.prefixes['alerts']}recent")
    
    def invalidate_alerts(self) -> int:
        """Invalidate alerts cache (after new alert)"""
        return self.delete_pattern(f"{self.prefixes['alerts']}*")
    
    # ======================== PUBSUB FOR REAL-TIME ========================
    
    def publish_alert(self, alert: Dict) -> bool:
        """Publish new alert to subscribers"""
        if not self.client:
            return False
        
        try:
            message = json.dumps({
                'type': 'new_alert',
                'alert': alert,
                'timestamp': datetime.now().isoformat()
            })
            self.client.publish('fraud:alerts:channel', message)
            return True
        except redis.RedisError as e:
            logger.warning(f"Redis PUBLISH error: {e}")
        
        return False
    
    def subscribe_alerts(self):
        """Subscribe to alerts channel"""
        if not self.client:
            return None
        
        try:
            pubsub = self.client.pubsub()
            pubsub.subscribe('fraud:alerts:channel')
            return pubsub
        except redis.RedisError as e:
            logger.warning(f"Redis SUBSCRIBE error: {e}")
        
        return None
    
    # ======================== STATS ========================
    
    def get_stats(self) -> Dict:
        """Get cache statistics"""
        if not self.client:
            return {'connected': False, 'keys': 0}
        
        try:
            info = self.client.info('memory')
            keys = self.client.dbsize()
            
            return {
                'connected': True,
                'keys': keys,
                'used_memory': info.get('used_memory_human', 'N/A'),
                'peak_memory': info.get('used_memory_peak_human', 'N/A'),
            }
        except redis.RedisError as e:
            logger.warning(f"Redis INFO error: {e}")
            return {'connected': False, 'error': str(e)}
    
    def flush_all(self) -> bool:
        """Flush all fraud detection cache (use with caution!)"""
        if not self.client:
            return False
        
        try:
            # Only delete our prefixed keys, not all Redis data
            for prefix in self.prefixes.values():
                self.delete_pattern(f"{prefix}*")
            return True
        except redis.RedisError as e:
            logger.warning(f"Redis FLUSH error: {e}")
        
        return False


# Decorator for caching function results
def cached(ttl: int = 300, key_prefix: str = 'func'):
    """Decorator to cache function results"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = redis_cache
            if not cache.is_connected:
                return await func(*args, **kwargs)
            
            # Generate cache key
            key = cache._generate_key(
                f"fraud:{key_prefix}:",
                func.__name__,
                *[str(a) for a in args[1:] if not hasattr(a, '__dict__')],  # Skip self/cls/db
                **{k: str(v) for k, v in kwargs.items()}
            )
            
            # Try to get from cache
            result = cache.get(key)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            cache.set(key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


# Global cache instance
redis_cache = RedisCache()


# Helper function to get cache instance
def get_cache() -> RedisCache:
    """Get the global Redis cache instance"""
    return redis_cache
