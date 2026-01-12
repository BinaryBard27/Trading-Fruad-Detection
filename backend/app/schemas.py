"""
backend/app/models.py
Pydantic models for request/response validation
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


# Enums
class TradeType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class RiskProfile(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AlertLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UserRole(str, Enum):
    USER = "user"
    ANALYST = "analyst"
    ADMIN = "admin"


# User Models
class UserBase(BaseModel):
    username: str
    email: EmailStr
    role: UserRole = UserRole.USER


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class User(UserBase):
    user_id: int
    account_created_at: datetime
    typical_order_size: float
    typical_daily_trades: int
    risk_profile: RiskProfile
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None


# Trade Models
class TradeBase(BaseModel):
    user_id: int
    stock_id: int
    trade_type: TradeType
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)


class TradeCreate(TradeBase):
    pass


class Trade(TradeBase):
    trade_id: int
    total_value: float
    timestamp: datetime
    is_fraudulent: bool
    fraud_type: Optional[str] = None

    class Config:
        from_attributes = True


# Fraud Analysis Models
class FraudAnalysisRequest(BaseModel):
    user_id: int
    stock_id: int
    trade_type: TradeType
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    timestamp: Optional[datetime] = None


class FraudAnalysisResponse(BaseModel):
    trade_id: Optional[int] = None
    is_fraud: bool
    risk_score: float
    ml_score: float
    alert_level: AlertLevel
    detected_patterns: Dict[str, bool]
    explanation: str
    timestamp: datetime
    processing_time_ms: Optional[float] = None


# Alert Models
class AlertBase(BaseModel):
    trade_id: int
    risk_score: float
    detected_patterns: Dict
    alert_level: AlertLevel


class AlertCreate(AlertBase):
    pass


class Alert(AlertBase):
    alert_id: int
    created_at: datetime
    reviewed: bool
    reviewer_notes: Optional[str] = None
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AlertUpdate(BaseModel):
    reviewed: bool
    reviewer_notes: Optional[str] = None


class AlertWithDetails(Alert):
    username: str
    email: str
    stock_symbol: str
    company_name: str
    trade_type: TradeType
    quantity: int
    price: float
    total_value: float
    trade_timestamp: datetime


# Statistics Models
class SystemStats(BaseModel):
    total_trades: int
    total_alerts: int
    fraud_rate: float
    avg_risk_score: float
    alerts_by_level: Dict[str, int]
    recent_alerts: List[AlertWithDetails]


class UserBehaviorStats(BaseModel):
    user_id: int
    username: str
    total_trades: int
    buy_trades: int
    sell_trades: int
    total_volume: float
    avg_trade_size: float
    unique_stocks: int
    fraudulent_trades: int
    last_trade_date: Optional[datetime]
    risk_assessment: str


# Stock Models
class Stock(BaseModel):
    stock_id: int
    symbol: str
    company_name: str
    sector: str
    current_price: float

    class Config:
        from_attributes = True


# Response Models
class SuccessResponse(BaseModel):
    success: bool = True
    message: str
    data: Optional[Dict] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None


# Health Check
class HealthCheck(BaseModel):
    status: str
    timestamp: datetime
    database: str
    redis: str
    model_loaded: bool
