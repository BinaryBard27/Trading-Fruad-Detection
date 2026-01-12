"""
backend/app/config.py
Application configuration settings
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # App settings
    app_name: str = "Trading Fraud Detection API"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/fraud_detection"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    
    # JWT Authentication
    secret_key: str = "your-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # CORS
    allowed_origins: str = "*"
    
    # Model settings
    model_path: str = "models/"
    model_contamination: float = 0.2
    retrain_threshold: int = 1000
    
    # Fraud detection thresholds
    volume_spike_multiplier: float = 5.0
    rapid_trade_window: int = 120  # seconds
    rapid_trade_count: int = 10
    wash_trade_window: int = 300  # seconds
    unusual_hour_start: int = 20
    unusual_hour_end: int = 6
    alert_threshold: int = 70
    
    # Notification settings
    email_enabled: bool = False
    sms_enabled: bool = False
    enable_email_alerts: bool = False
    enable_sms_alerts: bool = False
    webhook_url: Optional[str] = None
    
    # Twilio (SMS)
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    
    # SendGrid (Email)
    sendgrid_api_key: Optional[str] = None
    sendgrid_from_email: Optional[str] = None
    
    # Alpaca (Trading API)
    alpaca_api_key: Optional[str] = None
    alpaca_secret_key: Optional[str] = None
    alpaca_base_url: str = "https://paper-api.alpaca.markets"
    
    # Use model_config instead of Config class (Pydantic v2 style)
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"  # Ignore any extra fields in .env
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Export settings instance
settings = get_settings()
