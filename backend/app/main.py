"""
backend/app/main.py
FastAPI Main Application - Trading Fraud Detection API
"""

import os
import sys
import time
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, status, Query, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import text
import json

# Add parent to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db, engine
from app.schemas import (
    Token, UserCreate, UserLogin, User, 
    TradeCreate, Trade, FraudAnalysisRequest, FraudAnalysisResponse,
    Alert, AlertUpdate, AlertWithDetails,
    Stock, SystemStats, UserBehaviorStats,
    SuccessResponse, ErrorResponse, HealthCheck,
    AlertLevel, TradeType
)
from app.auth import (
    get_password_hash, create_access_token, authenticate_user,
    get_current_active_user, require_admin, require_analyst,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from app.fraud_detector import FraudDetector
from app.websocket_manager import ws_manager, get_ws_manager, websocket_keepalive
from app.redis_cache import redis_cache, get_cache

# Initialize FastAPI app
app = FastAPI(
    title="Trading Fraud Detection API",
    description="Real-time ML-powered fraud detection for trading platforms",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize fraud detector
fraud_detector = FraudDetector(model_path='../models/')

# Background task reference
keepalive_task = None


# ==================== HEALTH CHECK ====================

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint"""
    return {
        "message": "Trading Fraud Detection API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check(db: Session = Depends(get_db)):
    """System health check"""
    # Check database
    try:
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    
    # Check if model is loaded
    model_loaded = fraud_detector.model is not None
    
    return HealthCheck(
        status="healthy" if db_status == "healthy" else "degraded",
        timestamp=datetime.now(),
        database=db_status,
        redis="not_configured",
        model_loaded=model_loaded
    )


# ==================== AUTHENTICATION ====================

@app.post("/api/auth/register", response_model=SuccessResponse, tags=["Authentication"])
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if username exists
    check_query = text("SELECT user_id FROM users WHERE username = :username")
    result = db.execute(check_query, {"username": user.username})
    if result.fetchone():
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Check if email exists
    check_email = text("SELECT user_id FROM users WHERE email = :email")
    result = db.execute(check_email, {"email": user.email})
    if result.fetchone():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    hashed_password = get_password_hash(user.password)
    insert_query = text("""
        INSERT INTO users (username, email, password_hash, role, typical_order_size, 
                          typical_daily_trades, risk_profile, is_active)
        VALUES (:username, :email, :password_hash, :role, 10000, 5, 'medium', true)
        RETURNING user_id
    """)
    
    result = db.execute(insert_query, {
        "username": user.username,
        "email": user.email,
        "password_hash": hashed_password,
        "role": user.role.value
    })
    db.commit()
    user_id = result.fetchone()[0]
    
    return SuccessResponse(
        message="User registered successfully",
        data={"user_id": user_id, "username": user.username}
    )


@app.post("/api/auth/login", response_model=Token, tags=["Authentication"])
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login and get access token"""
    user = authenticate_user(db, form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"], "role": user["role"]},
        expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")


@app.get("/api/auth/me", tags=["Authentication"])
async def get_current_user_info(current_user: dict = Depends(get_current_active_user)):
    """Get current user information"""
    return current_user


# ==================== TRADES ====================

@app.post("/api/trades", response_model=FraudAnalysisResponse, tags=["Trades"])
async def create_trade(
    trade: TradeCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new trade and analyze for fraud"""
    start_time = time.time()
    
    # Get user info
    user_query = text("""
        SELECT user_id, username, typical_order_size, typical_daily_trades, risk_profile
        FROM users WHERE user_id = :user_id
    """)
    user_result = db.execute(user_query, {"user_id": trade.user_id})
    user_row = user_result.fetchone()
    
    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get stock info
    stock_query = text("SELECT stock_id, symbol, current_price FROM stocks WHERE stock_id = :stock_id")
    stock_result = db.execute(stock_query, {"stock_id": trade.stock_id})
    stock_row = stock_result.fetchone()
    
    if not stock_row:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    # Calculate total value
    total_value = trade.quantity * trade.price
    timestamp = datetime.now()
    
    # Prepare trade data for fraud detection
    trade_data = {
        'user_id': trade.user_id,
        'stock_id': trade.stock_id,
        'trade_type': trade.trade_type.value,
        'quantity': trade.quantity,
        'price': trade.price,
        'total_value': total_value,
        'timestamp': timestamp,
        'typical_order_size': float(user_row[2]),
        'typical_daily_trades': user_row[3],
        'risk_profile': user_row[4],
        'stock_price': float(stock_row[2]),
        'hour': timestamp.hour,
        'day_of_week': timestamp.weekday()
    }
    
    # Get user's recent trades for pattern detection
    recent_query = text("""
        SELECT trade_id, stock_id, trade_type, quantity, price, timestamp
        FROM trades 
        WHERE user_id = :user_id 
        AND timestamp > :time_window
        ORDER BY timestamp DESC
        LIMIT 20
    """)
    recent_result = db.execute(recent_query, {
        "user_id": trade.user_id,
        "time_window": timestamp - timedelta(minutes=10)
    })
    
    import pandas as pd
    recent_trades = pd.DataFrame(recent_result.fetchall(), 
                                  columns=['trade_id', 'stock_id', 'trade_type', 
                                          'quantity', 'price', 'timestamp'])
    
    # Analyze for fraud
    try:
        fraud_result = fraud_detector.predict_fraud(trade_data, recent_trades)
    except Exception as e:
        # If model not loaded, use rule-based only
        fraud_result = {
            'is_fraud': False,
            'risk_score': 0,
            'ml_score': 0,
            'alert_level': 'low',
            'detected_patterns': {
                'wash_trading': False,
                'volume_spike': False,
                'unusual_timing': False,
                'rapid_trading': False
            },
            'explanation': f"Model not loaded: {str(e)}"
        }
    
    # Insert trade (note: total_value is GENERATED column in PostgreSQL)
    insert_trade = text("""
        INSERT INTO trades (user_id, stock_id, trade_type, quantity, price, 
                           timestamp, is_fraudulent, fraud_type)
        VALUES (:user_id, :stock_id, :trade_type, :quantity, :price,
                :timestamp, :is_fraudulent, :fraud_type)
        RETURNING trade_id
    """)
    
    # Determine fraud type
    fraud_type = None
    if fraud_result['is_fraud']:
        patterns = fraud_result['detected_patterns']
        if patterns.get('wash_trading'):
            fraud_type = 'wash_trading'
        elif patterns.get('volume_spike'):
            fraud_type = 'volume_spike'
        elif patterns.get('unusual_timing'):
            fraud_type = 'unusual_timing'
        elif patterns.get('rapid_trading'):
            fraud_type = 'rapid_trading'
        else:
            fraud_type = 'ml_detected'
    
    result = db.execute(insert_trade, {
        "user_id": int(trade.user_id),
        "stock_id": int(trade.stock_id),
        "trade_type": trade.trade_type.value,
        "quantity": int(trade.quantity),
        "price": float(trade.price),
        "timestamp": timestamp,
        "is_fraudulent": bool(fraud_result['is_fraud']),
        "fraud_type": fraud_type
    })
    trade_id = result.fetchone()[0]
    
    # Create alert if fraud detected
    alert_id = None
    is_fraud = bool(fraud_result['is_fraud'])
    risk_score = float(fraud_result['risk_score'])
    if is_fraud or risk_score >= 40:
        insert_alert = text("""
            INSERT INTO fraud_alerts (trade_id, risk_score, detected_patterns, alert_level, reviewed)
            VALUES (:trade_id, :risk_score, :detected_patterns, :alert_level, false)
            RETURNING alert_id
        """)
        alert_result = db.execute(insert_alert, {
            "trade_id": int(trade_id),
            "risk_score": float(fraud_result['risk_score']),
            "detected_patterns": json.dumps(fraud_result['detected_patterns']),
            "alert_level": str(fraud_result['alert_level'])
        })
        alert_id = alert_result.fetchone()[0]
    
    db.commit()
    
    # Broadcast alert via WebSocket if alert was created
    if alert_id:
        alert_data = {
            'alert_id': alert_id,
            'trade_id': trade_id,
            'user_id': trade.user_id,
            'stock_id': trade.stock_id,
            'trade_type': trade.trade_type.value,
            'quantity': trade.quantity,
            'price': float(trade.price),
            'total_value': float(total_value),
            'risk_score': fraud_result['risk_score'],
            'alert_level': fraud_result['alert_level'],
            'detected_patterns': fraud_result['detected_patterns'],
            'username': user_row[1] if len(user_row) > 1 else f"user_{trade.user_id}",
            'stock_symbol': stock_row[1] if len(stock_row) > 1 else f"stock_{trade.stock_id}",
            'created_at': timestamp.isoformat()
        }
        # Use background task for WebSocket broadcast (sync wrapper)
        background_tasks.add_task(broadcast_alert_sync, alert_data)
    
    processing_time = (time.time() - start_time) * 1000

    
    return FraudAnalysisResponse(
        trade_id=trade_id,
        is_fraud=fraud_result['is_fraud'],
        risk_score=fraud_result['risk_score'],
        ml_score=fraud_result['ml_score'],
        alert_level=AlertLevel(fraud_result['alert_level']),
        detected_patterns=fraud_result['detected_patterns'],
        explanation=fraud_result['explanation'],
        timestamp=timestamp,
        processing_time_ms=round(processing_time, 2)
    )


@app.get("/api/trades", tags=["Trades"])
async def get_trades(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user_id: Optional[int] = None,
    is_fraudulent: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get list of trades with filters"""
    query = """
        SELECT t.trade_id, t.user_id, t.stock_id, t.trade_type, t.quantity, 
               t.price, t.total_value, t.timestamp, t.is_fraudulent, t.fraud_type,
               u.username, s.symbol
        FROM trades t
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        WHERE 1=1
    """
    params = {}
    
    if user_id:
        query += " AND t.user_id = :user_id"
        params["user_id"] = user_id
    
    if is_fraudulent is not None:
        query += " AND t.is_fraudulent = :is_fraudulent"
        params["is_fraudulent"] = is_fraudulent
    
    query += " ORDER BY t.timestamp DESC LIMIT :limit OFFSET :skip"
    params["limit"] = limit
    params["skip"] = skip
    
    result = db.execute(text(query), params)
    trades = []
    for row in result.fetchall():
        trades.append({
            "trade_id": row[0],
            "user_id": row[1],
            "stock_id": row[2],
            "trade_type": row[3],
            "quantity": row[4],
            "price": float(row[5]),
            "total_value": float(row[6]),
            "timestamp": row[7],
            "is_fraudulent": row[8],
            "fraud_type": row[9],
            "username": row[10],
            "stock_symbol": row[11]
        })
    
    return trades


@app.get("/api/trades/{trade_id}", tags=["Trades"])
async def get_trade(
    trade_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get a specific trade by ID"""
    query = text("""
        SELECT t.trade_id, t.user_id, t.stock_id, t.trade_type, t.quantity,
               t.price, t.total_value, t.timestamp, t.is_fraudulent, t.fraud_type,
               u.username, u.email, s.symbol, s.company_name
        FROM trades t
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        WHERE t.trade_id = :trade_id
    """)
    
    result = db.execute(query, {"trade_id": trade_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Trade not found")
    
    return {
        "trade_id": row[0],
        "user_id": row[1],
        "stock_id": row[2],
        "trade_type": row[3],
        "quantity": row[4],
        "price": float(row[5]),
        "total_value": float(row[6]),
        "timestamp": row[7],
        "is_fraudulent": row[8],
        "fraud_type": row[9],
        "username": row[10],
        "email": row[11],
        "stock_symbol": row[12],
        "company_name": row[13]
    }


# ==================== ALERTS ====================

@app.get("/api/alerts", tags=["Alerts"])
async def get_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    alert_level: Optional[str] = None,
    reviewed: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get fraud alerts with filters"""
    query = """
        SELECT a.alert_id, a.trade_id, a.risk_score, a.detected_patterns,
               a.alert_level, a.created_at, a.reviewed, a.reviewer_notes,
               t.user_id, t.stock_id, t.trade_type, t.quantity, t.price,
               t.total_value, t.timestamp,
               u.username, u.email, s.symbol, s.company_name
        FROM fraud_alerts a
        JOIN trades t ON a.trade_id = t.trade_id
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        WHERE 1=1
    """
    params = {}
    
    if alert_level:
        query += " AND a.alert_level = :alert_level"
        params["alert_level"] = alert_level
    
    if reviewed is not None:
        query += " AND a.reviewed = :reviewed"
        params["reviewed"] = reviewed
    
    query += " ORDER BY a.created_at DESC LIMIT :limit OFFSET :skip"
    params["limit"] = limit
    params["skip"] = skip
    
    result = db.execute(text(query), params)
    alerts = []
    for row in result.fetchall():
        patterns = row[3]
        if isinstance(patterns, str):
            patterns = json.loads(patterns)
        
        alerts.append({
            "alert_id": row[0],
            "trade_id": row[1],
            "risk_score": float(row[2]),
            "detected_patterns": patterns,
            "alert_level": row[4],
            "created_at": row[5],
            "reviewed": row[6],
            "reviewer_notes": row[7],
            "user_id": row[8],
            "stock_id": row[9],
            "trade_type": row[10],
            "quantity": row[11],
            "price": float(row[12]),
            "total_value": float(row[13]),
            "trade_timestamp": row[14],
            "username": row[15],
            "email": row[16],
            "stock_symbol": row[17],
            "company_name": row[18]
        })
    
    return alerts


@app.get("/api/alerts/{alert_id}", tags=["Alerts"])
async def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get a specific alert by ID"""
    query = text("""
        SELECT a.alert_id, a.trade_id, a.risk_score, a.detected_patterns,
               a.alert_level, a.created_at, a.reviewed, a.reviewer_notes,
               a.reviewed_by, a.reviewed_at,
               t.user_id, t.stock_id, t.trade_type, t.quantity, t.price,
               t.total_value, t.timestamp,
               u.username, u.email, s.symbol, s.company_name
        FROM fraud_alerts a
        JOIN trades t ON a.trade_id = t.trade_id
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        WHERE a.alert_id = :alert_id
    """)
    
    result = db.execute(query, {"alert_id": alert_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    patterns = row[3]
    if isinstance(patterns, str):
        patterns = json.loads(patterns)
    
    return {
        "alert_id": row[0],
        "trade_id": row[1],
        "risk_score": float(row[2]),
        "detected_patterns": patterns,
        "alert_level": row[4],
        "created_at": row[5],
        "reviewed": row[6],
        "reviewer_notes": row[7],
        "reviewed_by": row[8],
        "reviewed_at": row[9],
        "user_id": row[10],
        "stock_id": row[11],
        "trade_type": row[12],
        "quantity": row[13],
        "price": float(row[14]),
        "total_value": float(row[15]),
        "trade_timestamp": row[16],
        "username": row[17],
        "email": row[18],
        "stock_symbol": row[19],
        "company_name": row[20]
    }


@app.put("/api/alerts/{alert_id}", tags=["Alerts"])
async def update_alert(
    alert_id: int,
    alert_update: AlertUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Update an alert (mark as reviewed)"""
    # Check if alert exists
    check_query = text("SELECT alert_id FROM fraud_alerts WHERE alert_id = :alert_id")
    result = db.execute(check_query, {"alert_id": alert_id})
    if not result.fetchone():
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Update alert
    update_query = text("""
        UPDATE fraud_alerts 
        SET reviewed = :reviewed, 
            reviewer_notes = :reviewer_notes,
            reviewed_by = :reviewed_by,
            reviewed_at = :reviewed_at
        WHERE alert_id = :alert_id
    """)
    
    db.execute(update_query, {
        "alert_id": alert_id,
        "reviewed": alert_update.reviewed,
        "reviewer_notes": alert_update.reviewer_notes,
        "reviewed_by": current_user["user_id"],
        "reviewed_at": datetime.now() if alert_update.reviewed else None
    })
    db.commit()
    
    return SuccessResponse(message="Alert updated successfully")


# ==================== USERS ====================

@app.get("/api/users", tags=["Users"])
async def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get list of users"""
    query = text("""
        SELECT user_id, username, email, role, typical_order_size,
               typical_daily_trades, risk_profile, is_active, account_created_at
        FROM users
        ORDER BY user_id
        LIMIT :limit OFFSET :skip
    """)
    
    result = db.execute(query, {"limit": limit, "skip": skip})
    users = []
    for row in result.fetchall():
        users.append({
            "user_id": row[0],
            "username": row[1],
            "email": row[2],
            "role": row[3],
            "typical_order_size": float(row[4]) if row[4] else 0,
            "typical_daily_trades": row[5],
            "risk_profile": row[6],
            "is_active": row[7],
            "account_created_at": row[8]
        })
    
    return users


@app.get("/api/users/{user_id}", tags=["Users"])
async def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get a specific user by ID"""
    query = text("""
        SELECT user_id, username, email, role, typical_order_size,
               typical_daily_trades, risk_profile, is_active, account_created_at
        FROM users WHERE user_id = :user_id
    """)
    
    result = db.execute(query, {"user_id": user_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "user_id": row[0],
        "username": row[1],
        "email": row[2],
        "role": row[3],
        "typical_order_size": float(row[4]) if row[4] else 0,
        "typical_daily_trades": row[5],
        "risk_profile": row[6],
        "is_active": row[7],
        "account_created_at": row[8]
    }


@app.get("/api/users/{user_id}/behavior", response_model=UserBehaviorStats, tags=["Users"])
async def get_user_behavior(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get user trading behavior statistics"""
    # Get user info
    user_query = text("SELECT username FROM users WHERE user_id = :user_id")
    user_result = db.execute(user_query, {"user_id": user_id})
    user_row = user_result.fetchone()
    
    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get trading statistics
    stats_query = text("""
        SELECT 
            COUNT(*) as total_trades,
            SUM(CASE WHEN trade_type = 'BUY' THEN 1 ELSE 0 END) as buy_trades,
            SUM(CASE WHEN trade_type = 'SELL' THEN 1 ELSE 0 END) as sell_trades,
            COALESCE(SUM(total_value), 0) as total_volume,
            COALESCE(AVG(total_value), 0) as avg_trade_size,
            COUNT(DISTINCT stock_id) as unique_stocks,
            SUM(CASE WHEN is_fraudulent THEN 1 ELSE 0 END) as fraudulent_trades,
            MAX(timestamp) as last_trade_date
        FROM trades
        WHERE user_id = :user_id
    """)
    
    result = db.execute(stats_query, {"user_id": user_id})
    row = result.fetchone()
    
    # Determine risk assessment
    fraud_rate = row[6] / row[0] if row[0] > 0 else 0
    if fraud_rate > 0.1:
        risk_assessment = "high_risk"
    elif fraud_rate > 0.05:
        risk_assessment = "medium_risk"
    else:
        risk_assessment = "low_risk"
    
    return UserBehaviorStats(
        user_id=user_id,
        username=user_row[0],
        total_trades=row[0],
        buy_trades=row[1] or 0,
        sell_trades=row[2] or 0,
        total_volume=float(row[3]),
        avg_trade_size=float(row[4]),
        unique_stocks=row[5],
        fraudulent_trades=row[6] or 0,
        last_trade_date=row[7],
        risk_assessment=risk_assessment
    )


# ==================== STOCKS ====================

@app.get("/api/stocks", tags=["Stocks"])
async def get_stocks(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    sector: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get list of stocks"""
    query = "SELECT stock_id, symbol, company_name, sector, current_price FROM stocks WHERE 1=1"
    params = {}
    
    if sector:
        query += " AND sector = :sector"
        params["sector"] = sector
    
    query += " ORDER BY symbol LIMIT :limit OFFSET :skip"
    params["limit"] = limit
    params["skip"] = skip
    
    result = db.execute(text(query), params)
    stocks = []
    for row in result.fetchall():
        stocks.append({
            "stock_id": row[0],
            "symbol": row[1],
            "company_name": row[2],
            "sector": row[3],
            "current_price": float(row[4])
        })
    
    return stocks


@app.get("/api/stocks/{stock_id}", tags=["Stocks"])
async def get_stock(stock_id: int, db: Session = Depends(get_db)):
    """Get a specific stock by ID"""
    query = text("""
        SELECT stock_id, symbol, company_name, sector, current_price
        FROM stocks WHERE stock_id = :stock_id
    """)
    
    result = db.execute(query, {"stock_id": stock_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    return {
        "stock_id": row[0],
        "symbol": row[1],
        "company_name": row[2],
        "sector": row[3],
        "current_price": float(row[4])
    }


# ==================== DASHBOARD / STATISTICS ====================

@app.get("/api/dashboard/stats", tags=["Dashboard"])
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get dashboard statistics"""
    # Total trades
    trades_query = text("SELECT COUNT(*), SUM(CASE WHEN is_fraudulent THEN 1 ELSE 0 END) FROM trades")
    trades_result = db.execute(trades_query)
    trades_row = trades_result.fetchone()
    total_trades = trades_row[0] or 0
    fraudulent_trades = trades_row[1] or 0
    
    # Total alerts and average risk score
    alerts_query = text("SELECT COUNT(*), AVG(risk_score) FROM fraud_alerts")
    alerts_result = db.execute(alerts_query)
    alerts_row = alerts_result.fetchone()
    total_alerts = alerts_row[0] or 0
    avg_risk_score = float(alerts_row[1]) if alerts_row[1] else 0
    
    # Alerts by level
    level_query = text("""
        SELECT alert_level, COUNT(*) 
        FROM fraud_alerts 
        GROUP BY alert_level
    """)
    level_result = db.execute(level_query)
    alerts_by_level = {}
    for row in level_result.fetchall():
        alerts_by_level[row[0]] = row[1]
    
    # Recent alerts
    recent_query = text("""
        SELECT a.alert_id, a.trade_id, a.risk_score, a.alert_level, a.created_at,
               t.trade_type, t.quantity, t.price, t.total_value,
               u.username, s.symbol
        FROM fraud_alerts a
        JOIN trades t ON a.trade_id = t.trade_id
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        ORDER BY a.created_at DESC
        LIMIT 10
    """)
    recent_result = db.execute(recent_query)
    recent_alerts = []
    for row in recent_result.fetchall():
        recent_alerts.append({
            "alert_id": row[0],
            "trade_id": row[1],
            "risk_score": float(row[2]),
            "alert_level": row[3],
            "created_at": row[4],
            "trade_type": row[5],
            "quantity": row[6],
            "price": float(row[7]),
            "total_value": float(row[8]),
            "username": row[9],
            "stock_symbol": row[10]
        })
    
    # Fraud rate
    fraud_rate = (fraudulent_trades / total_trades * 100) if total_trades > 0 else 0
    
    return {
        "total_trades": total_trades,
        "total_alerts": total_alerts,
        "fraudulent_trades": fraudulent_trades,
        "fraud_rate": round(fraud_rate, 2),
        "avg_risk_score": round(avg_risk_score, 2),
        "alerts_by_level": alerts_by_level,
        "recent_alerts": recent_alerts,
        "model_loaded": fraud_detector.model is not None
    }


@app.get("/api/dashboard/trends", tags=["Dashboard"])
async def get_fraud_trends(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get fraud detection trends over time"""
    query = text("""
        SELECT 
            DATE(timestamp) as trade_date,
            COUNT(*) as total_trades,
            SUM(CASE WHEN is_fraudulent THEN 1 ELSE 0 END) as fraudulent_trades
        FROM trades
        WHERE timestamp >= :start_date
        GROUP BY DATE(timestamp)
        ORDER BY trade_date
    """)
    
    result = db.execute(query, {"start_date": datetime.now() - timedelta(days=days)})
    
    trends = []
    for row in result.fetchall():
        fraud_rate = (row[2] / row[1] * 100) if row[1] > 0 else 0
        trends.append({
            "date": row[0].isoformat() if hasattr(row[0], 'isoformat') else str(row[0]),
            "total_trades": row[1],
            "fraudulent_trades": row[2],
            "fraud_rate": round(fraud_rate, 2)
        })
    
    return trends


# ==================== MODEL MANAGEMENT ====================

@app.post("/api/model/train", tags=["Model"])
async def train_model(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_active_user)
):
    """Trigger model retraining (admin only)"""
    if current_user["role"] not in ["admin", "analyst"]:
        raise HTTPException(status_code=403, detail="Admin or analyst access required")
    
    def train_in_background():
        fraud_detector.train_model()
    
    background_tasks.add_task(train_in_background)
    
    return SuccessResponse(
        message="Model training started in background",
        data={"status": "training"}
    )


@app.get("/api/model/status", tags=["Model"])
async def get_model_status(current_user: dict = Depends(get_current_active_user)):
    """Get current model status"""
    return {
        "model_loaded": fraud_detector.model is not None,
        "scaler_loaded": fraud_detector.scaler is not None,
        "feature_count": len(fraud_detector.feature_names) if fraud_detector.feature_names else 0,
        "thresholds": fraud_detector.thresholds
    }


# ==================== FRAUD ANALYSIS ====================

@app.post("/api/analyze", response_model=FraudAnalysisResponse, tags=["Fraud Analysis"])
async def analyze_trade(
    request: FraudAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Analyze a trade for fraud without saving"""
    start_time = time.time()
    
    # Get user info
    user_query = text("""
        SELECT user_id, username, typical_order_size, typical_daily_trades, risk_profile
        FROM users WHERE user_id = :user_id
    """)
    user_result = db.execute(user_query, {"user_id": request.user_id})
    user_row = user_result.fetchone()
    
    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get stock info
    stock_query = text("SELECT stock_id, symbol, current_price FROM stocks WHERE stock_id = :stock_id")
    stock_result = db.execute(stock_query, {"stock_id": request.stock_id})
    stock_row = stock_result.fetchone()
    
    if not stock_row:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    # Calculate values
    total_value = request.quantity * request.price
    timestamp = request.timestamp or datetime.now()
    
    # Prepare trade data
    trade_data = {
        'user_id': request.user_id,
        'stock_id': request.stock_id,
        'trade_type': request.trade_type.value,
        'quantity': request.quantity,
        'price': request.price,
        'total_value': total_value,
        'timestamp': timestamp,
        'typical_order_size': float(user_row[2]),
        'typical_daily_trades': user_row[3],
        'risk_profile': user_row[4],
        'stock_price': float(stock_row[2]),
        'hour': timestamp.hour,
        'day_of_week': timestamp.weekday()
    }
    
    # Analyze
    try:
        fraud_result = fraud_detector.predict_fraud(trade_data, None)
    except Exception as e:
        fraud_result = {
            'is_fraud': False,
            'risk_score': 0,
            'ml_score': 0,
            'alert_level': 'low',
            'detected_patterns': {
                'wash_trading': False,
                'volume_spike': False,
                'unusual_timing': False,
                'rapid_trading': False
            },
            'explanation': f"Analysis error: {str(e)}"
        }
    
    processing_time = (time.time() - start_time) * 1000
    
    return FraudAnalysisResponse(
        trade_id=None,
        is_fraud=fraud_result['is_fraud'],
        risk_score=fraud_result['risk_score'],
        ml_score=fraud_result['ml_score'],
        alert_level=AlertLevel(fraud_result['alert_level']),
        detected_patterns=fraud_result['detected_patterns'],
        explanation=fraud_result['explanation'],
        timestamp=timestamp,
        processing_time_ms=round(processing_time, 2)
    )


# ==================== WEBSOCKET ENDPOINTS ====================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for real-time updates"""
    await ws_manager.connect(websocket, rooms=['alerts', 'dashboard', 'trades'])
    
    try:
        while True:
            # Wait for messages from client
            data = await websocket.receive_json()
            
            # Handle client messages
            message_type = data.get('type')
            
            if message_type == 'subscribe':
                # Subscribe to additional rooms
                rooms = data.get('rooms', [])
                for room in rooms:
                    ws_manager.join_room(websocket, room)
                await ws_manager.send_personal_message({
                    'type': 'subscribed',
                    'rooms': rooms
                }, websocket)
                
            elif message_type == 'unsubscribe':
                # Unsubscribe from rooms
                rooms = data.get('rooms', [])
                for room in rooms:
                    ws_manager.leave_room(websocket, room)
                    
            elif message_type == 'ping':
                # Respond to ping
                await ws_manager.send_personal_message({
                    'type': 'pong',
                    'timestamp': datetime.now().isoformat()
                }, websocket)
                
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)


@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    """Dedicated WebSocket endpoint for alerts only"""
    await ws_manager.connect(websocket, rooms=['alerts'])
    
    try:
        while True:
            # Keep connection alive, just listen
            data = await websocket.receive_json()
            
            if data.get('type') == 'ping':
                await ws_manager.send_personal_message({
                    'type': 'pong',
                    'timestamp': datetime.now().isoformat()
                }, websocket)
                
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)


@app.get("/api/websocket/stats", tags=["WebSocket"])
async def get_websocket_stats(current_user: dict = Depends(get_current_active_user)):
    """Get WebSocket connection statistics"""
    return ws_manager.get_stats()


# ==================== CACHE MANAGEMENT ====================

@app.get("/api/cache/stats", tags=["Cache"])
async def get_cache_stats(current_user: dict = Depends(get_current_active_user)):
    """Get Redis cache statistics"""
    return {
        "redis": redis_cache.get_stats(),
        "connected": redis_cache.is_connected
    }


@app.post("/api/cache/invalidate", tags=["Cache"])
async def invalidate_cache(
    cache_type: str = Query(..., description="Type of cache to invalidate: dashboard, alerts, all"),
    current_user: dict = Depends(get_current_active_user)
):
    """Invalidate cache (admin only)"""
    if current_user["role"] not in ["admin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if cache_type == "dashboard":
        count = redis_cache.invalidate_dashboard()
    elif cache_type == "alerts":
        count = redis_cache.invalidate_alerts()
    elif cache_type == "all":
        redis_cache.flush_all()
        count = -1  # Unknown
    else:
        raise HTTPException(status_code=400, detail="Invalid cache type")
    
    return SuccessResponse(
        message=f"Cache invalidated: {cache_type}",
        data={"keys_deleted": count}
    )


# ==================== STARTUP / SHUTDOWN ====================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global keepalive_task
    
    print("🚀 Starting Trading Fraud Detection API...")
    
    # Load ML model
    try:
        if fraud_detector.load_model():
            print("✅ Fraud detection model loaded")
        else:
            print("⚠️  Model not found. Train the model first.")
    except Exception as e:
        print(f"⚠️  Error loading model: {e}")
    
    # Test Redis connection
    if redis_cache.is_connected:
        print("✅ Redis cache connected")
    else:
        print("⚠️  Redis not available. Caching disabled.")
    
    # Start WebSocket keepalive background task
    keepalive_task = asyncio.create_task(websocket_keepalive())
    print("✅ WebSocket keepalive started")
    
    print("🎉 API ready to accept connections!")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global keepalive_task
    
    print("👋 Shutting down Trading Fraud Detection API...")
    
    # Cancel keepalive task
    if keepalive_task:
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass
    
    # Close all WebSocket connections
    for connection in ws_manager.active_connections[:]:
        try:
            await connection.close()
        except:
            pass
    
    print("✅ Cleanup complete")


# ==================== HELPER: BROADCAST ALERT ====================

async def broadcast_new_alert(alert_data: dict):
    """Helper function to broadcast alert via WebSocket and Redis pub/sub"""
    try:
        # Broadcast via WebSocket
        await ws_manager.broadcast_alert(alert_data)
    except Exception as e:
        print(f"⚠️ WebSocket broadcast error: {e}")
    
    try:
        # Publish to Redis for other instances
        redis_cache.publish_alert(alert_data)
        
        # Invalidate alerts cache
        redis_cache.invalidate_alerts()
    except Exception as e:
        print(f"⚠️ Redis publish error: {e}")


def broadcast_alert_sync(alert_data: dict):
    """Sync wrapper for background task - safely broadcasts alert"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Create task if loop is running
            asyncio.create_task(broadcast_new_alert(alert_data))
        else:
            loop.run_until_complete(broadcast_new_alert(alert_data))
    except RuntimeError:
        # No event loop, create one
        asyncio.run(broadcast_new_alert(alert_data))
    except Exception as e:
        print(f"⚠️ Broadcast error: {e}")


# Run with: uvicorn app.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

