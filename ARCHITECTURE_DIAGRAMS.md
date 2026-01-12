# Trading Fraud Detection System - Architecture Diagrams

This document contains visual architecture diagrams and system flow charts for the Trading Fraud Detection System.

---

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   Browser    │  │  Mobile App  │  │   Third-party API    │  │
│  │  (Frontend)  │  │   (Future)   │  │    Integration       │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
│         │                  │                      │              │
└─────────┼──────────────────┼──────────────────────┼──────────────┘
          │                  │                      │
          │  HTTP/HTTPS      │  HTTP/HTTPS          │  HTTP/HTTPS
          │  WebSocket       │                      │
          │                  │                      │
┌─────────▼──────────────────▼──────────────────────▼──────────────┐
│                      API GATEWAY / LOAD BALANCER                 │
│                         (Nginx / Cloud Load Balancer)            │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
        ┌───────▼────────┐       ┌───────▼────────┐
        │   Static Files │       │   API Routes   │
        │   (Frontend)   │       │   (Backend)    │
        └────────────────┘       └───────┬────────┘
                                          │
┌─────────────────────────────────────────▼─────────────────────────┐
│                        FASTAPI BACKEND                            │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                    API ENDPOINTS                           │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐ │  │
│  │  │  Auth    │ │  Trades  │ │  Alerts  │ │  Dashboard   │ │  │
│  │  │  Users   │ │  Stocks  │ │  Model   │ │  Analytics   │ │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────────┘ │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              FRAUD DETECTION ENGINE                        │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │  │
│  │  │ Rule-Based   │  │   ML Models  │  │   Ensemble   │    │  │
│  │  │   Checks     │  │  (3 Models)  │  │  Scoring     │    │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘    │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              WEBSOCKET MANAGER                             │  │
│  │  Real-time alert broadcasting                              │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              NOTIFICATION SERVICE                          │  │
│  │  Email, SMS, Webhook notifications                         │  │
│  └────────────────────────────────────────────────────────────┘  │
└────────────┬───────────────────┬───────────────────┬─────────────┘
             │                   │                   │
    ┌────────▼────────┐  ┌──────▼──────┐  ┌────────▼────────┐
    │   PostgreSQL    │  │    Redis    │  │   ML Models     │
    │    Database     │  │    Cache    │  │   (Pickle)      │
    │                 │  │             │  │                 │
    │  - Users        │  │  - Predictions│ │  - Isolation    │
    │  - Trades       │  │  - Dashboard │ │    Forest       │
    │  - Alerts       │  │  - Stats     │ │  - Random       │
    │  - Stocks       │  │  - Sessions  │ │    Forest       │
    │                 │  │             │ │  - Gradient     │
    │                 │  │             │ │    Boosting     │
    └─────────────────┘  └─────────────┘ └─────────────────┘
```

---

## Data Flow - Trade Analysis

```
┌─────────────┐
│   Client    │
│  Submits    │
│   Trade     │
└──────┬──────┘
       │
       │ POST /api/trades
       │ {user_id, stock_id, trade_type, quantity, price}
       ▼
┌─────────────────────────────────────────────────────────┐
│              FASTAPI ENDPOINT                            │
│  POST /api/trades                                        │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [1] Validate JWT Token
       │   └─► auth.py: get_current_active_user()
       │
       ├─► [2] Fetch User Profile
       │   └─► database.py: SELECT FROM users
       │
       ├─► [3] Fetch Stock Info
       │   └─► database.py: SELECT FROM stocks
       │
       ├─► [4] Fetch Recent Trades (last 10 minutes)
       │   └─► database.py: SELECT FROM trades
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│         FRAUD DETECTION ENGINE                          │
│         fraud_detector.py: predict_fraud()              │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [5] Rule-Based Checks
       │   ├─► Volume Spike? (size > 4x typical)
       │   ├─► Unusual Timing? (outside 6am-8pm)
       │   ├─► Wash Trading? (quick buy/sell)
       │   └─► Rapid Trading? (>8 trades in 2min)
       │
       ├─► [6] Feature Engineering
       │   ├─► Extract 40+ features
       │   ├─► Calculate deviations
       │   ├─► Time-based features
       │   └─► User behavior features
       │
       ├─► [7] ML Model Prediction
       │   ├─► Scale features (StandardScaler)
       │   ├─► Isolation Forest → anomaly score
       │   ├─► Random Forest → fraud probability
       │   ├─► Gradient Boosting → fraud probability
       │   └─► Ensemble: weighted average
       │
       ├─► [8] Combine Results
       │   ├─► ML Score: 0-1
       │   ├─► Rule Violations: +10-30 points
       │   ├─► Risk Score: 0-100
       │   └─► Alert Level: low/medium/high/critical
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│              SAVE TO DATABASE                           │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [9] Insert Trade
       │   └─► INSERT INTO trades
       │
       ├─► [10] If Risk Score >= 40:
       │   ├─► Create Alert
       │   │   └─► INSERT INTO fraud_alerts
       │   │
       │   ├─► Broadcast via WebSocket
       │   │   └─► websocket_manager.py: broadcast_alert()
       │   │
       │   └─► Send Notifications (if enabled)
       │       └─► notification_service.py: send_fraud_alert()
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│              RETURN RESPONSE                            │
│  {                                                      │
│    trade_id, is_fraud, risk_score, ml_score,           │
│    alert_level, detected_patterns, explanation,        │
│    timestamp, processing_time_ms                       │
│  }                                                      │
└──────┬───────────────────────────────────────────────────┘
       │
       ▼
┌─────────────┐
│   Client    │
│  Receives   │
│  Analysis   │
│  Result     │
└─────────────┘
```

---

## Authentication Flow

```
┌─────────────┐
│   Client    │
│  Login      │
│  Request    │
└──────┬──────┘
       │
       │ POST /api/auth/login
       │ {username, password}
       ▼
┌─────────────────────────────────────────────────────────┐
│         AUTHENTICATION ENDPOINT                         │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [1] Validate Credentials
       │   └─► auth.py: authenticate_user()
       │       ├─► Query database for user
       │       └─► Verify password (bcrypt)
       │
       ├─► [2] Generate JWT Token
       │   └─► auth.py: create_access_token()
       │       ├─► Encode: {username, role, exp}
       │       └─► Sign with SECRET_KEY
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│              RETURN TOKEN                               │
│  {access_token: "eyJhbG...", token_type: "bearer"}     │
└──────┬───────────────────────────────────────────────────┘
       │
       ▼
┌─────────────┐
│   Client    │
│  Stores     │
│  Token      │
└──────┬──────┘
       │
       │ Subsequent Requests:
       │ Authorization: Bearer <token>
       ▼
┌─────────────────────────────────────────────────────────┐
│         PROTECTED ENDPOINT                              │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [3] Validate Token
       │   └─► auth.py: get_current_user()
       │       ├─► Decode JWT
       │       ├─► Verify signature
       │       ├─► Check expiration
       │       └─► Fetch user from DB
       │
       ├─► [4] Check Permissions
       │   └─► Role-based access control
       │       ├─► user: basic access
       │       ├─► analyst: + model training
       │       └─► admin: full access
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│         EXECUTE ENDPOINT LOGIC                          │
└─────────────────────────────────────────────────────────┘
```

---

## WebSocket Real-time Alert Flow

```
┌─────────────┐
│   Client    │
│  Connects   │
│  to /ws     │
└──────┬──────┘
       │
       │ WebSocket Connection
       ▼
┌─────────────────────────────────────────────────────────┐
│         WEBSOCKET ENDPOINT                              │
│         websocket_manager.py                            │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [1] Accept Connection
       │   └─► ConnectionManager.connect()
       │       ├─► Add to active_connections
       │       ├─► Subscribe to 'alerts' room
       │       └─► Send welcome message
       │
       ├─► [2] Handle Client Messages
       │   ├─► subscribe: Join additional rooms
       │   ├─► unsubscribe: Leave rooms
       │   └─► ping: Respond with pong
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│         FRAUD DETECTED                                  │
│         (Separate trade processing)                     │
└──────┬───────────────────────────────────────────────────┘
       │
       │ Alert Created
       ▼
┌─────────────────────────────────────────────────────────┐
│         BROADCAST ALERT                                 │
│         websocket_manager.broadcast_alert()             │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► [3] Format Alert Message
       │   └─► {type: "new_alert", alert: {...}, timestamp}
       │
       ├─► [4] Broadcast to Room
       │   └─► Send to all connections in 'alerts' room
       │       ├─► For each connection:
       │       │   ├─► Try send_json()
       │       │   └─► On error: disconnect()
       │
       ▼
┌─────────────┐
│   Client    │
│  Receives   │
│  Alert      │
│  Update     │
└──────┬──────┘
       │
       │ Display in UI
       ▼
┌─────────────┐
│  Dashboard  │
│  Updates    │
│  Real-time  │
└─────────────┘
```

---

## Database Schema Relationships

```
┌─────────────────┐
│     USERS       │
├─────────────────┤
│ user_id (PK)    │◄──────┐
│ username        │       │
│ email           │       │
│ password_hash   │       │
│ role            │       │
│ typical_order_  │       │
│   size          │       │
│ typical_daily_  │       │
│   trades        │       │
│ risk_profile    │       │
│ is_active       │       │
│ account_created │       │
│   _at           │       │
└─────────────────┘       │
                          │
                          │ user_id (FK)
                          │
┌─────────────────┐       │  ┌─────────────────┐
│     TRADES      │       │  │  FRAUD_ALERTS   │
├─────────────────┤       │  ├─────────────────┤
│ trade_id (PK)   │       │  │ alert_id (PK)   │
│ user_id (FK)    ├───────┘  │ trade_id (FK)   ├──────┐
│ stock_id (FK)   ├──────────┤ risk_score      │      │
│ trade_type      │          │ detected_       │      │
│ quantity        │          │   patterns      │      │
│ price           │          │ alert_level     │      │
│ total_value     │          │ created_at      │      │
│ timestamp       │          │ reviewed        │      │
│ is_fraudulent   │          │ reviewer_notes  │      │
│ fraud_type      │          │ reviewed_by     │      │
└─────────────────┘          │ reviewed_at     │      │
         │                   └─────────────────┘      │
         │ stock_id (FK)                              │
         │                                            │
         │                                            │
┌────────▼────────┐                                   │
│     STOCKS      │                                   │
├─────────────────┤                                   │
│ stock_id (PK)   │                                   │
│ symbol          │                                   │
│ company_name    │                                   │
│ sector          │                                   │
│ current_price   │                                   │
└─────────────────┘                                   │
                                                      │
                                                      │ reviewed_by (FK)
                                                      │
                                              ┌───────┘
                                              │
                                              │
                                    (References USERS.user_id)
```

---

## ML Model Ensemble Architecture

```
┌─────────────────────────────────────────────────────────┐
│              TRADE DATA                                 │
│  {user_id, stock_id, trade_type, quantity, price, ...} │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│         FEATURE ENGINEERING                             │
│         fraud_detector.py: engineer_features()          │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Basic Features: quantity, price, total_value    │  │
│  │  Deviation Features: size_deviation, size_ratio  │  │
│  │  Time Features: hour, day_of_week, is_weekend    │  │
│  │  Price Features: price_deviation, extreme_price  │  │
│  │  User Features: user_avg_value, value_zscore     │  │
│  │  Stock Features: stock_popularity                 │  │
│  │  Interaction Features: size_time_interaction     │  │
│  │  Total: 40+ features                              │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│         FEATURE SCALING                                 │
│         StandardScaler.transform()                      │
└────────────────┬────────────────────────────────────────┘
                 │
                 ├─────────────────────┬──────────────────┐
                 │                     │                  │
                 ▼                     ▼                  ▼
┌─────────────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│   ISOLATION FOREST      │ │  RANDOM FOREST   │ │ GRADIENT BOOSTING│
│   (Anomaly Detection)   │ │ (Classification) │ │ (Classification) │
│                         │ │                  │ │                  │
│  score_samples() ──────┐│ │predict_proba()──┐│ │predict_proba()──┐│
│  → anomaly_score       ││ │→ fraud_prob     ││ │→ fraud_prob     ││
└─────────────────────────┘│ └──────────────────┘│ └──────────────────┘│
                           │                     │                  │
                           │                     │                  │
                           ▼                     ▼                  ▼
                  ┌──────────────────────────────────────────────┐
                  │         ENSEMBLE SCORING                     │
                  │                                              │
                  │  Convert IF score to probability             │
                  │  if_probs = 1 / (1 + exp(anomaly_score))    │
                  │                                              │
                  │  Weighted Average:                           │
                  │  ensemble_probs =                            │
                  │    0.2 * if_probs +                          │
                  │    0.4 * rf_probs +                          │
                  │    0.4 * gb_probs                            │
                  │                                              │
                  │  ML Score = ensemble_probs                   │
                  └────────────────┬─────────────────────────────┘
                                   │
                                   ▼
                  ┌──────────────────────────────────────────────┐
                  │         RULE-BASED CHECKS                    │
                  │                                              │
                  │  Volume Spike?       → +20 points            │
                  │  Unusual Timing?     → +15 points            │
                  │  Wash Trading?       → +30 points            │
                  │  Rapid Trading?      → +25 points            │
                  └────────────────┬─────────────────────────────┘
                                   │
                                   ▼
                  ┌──────────────────────────────────────────────┐
                  │         FINAL RISK SCORE                     │
                  │                                              │
                  │  risk_score =                                │
                  │    (ml_score * 100) +                        │
                  │    rule_violation_points                     │
                  │                                              │
                  │  Alert Level:                                │
                  │    0-39:   low                               │
                  │    40-59:  medium                            │
                  │    60-79:  high                              │
                  │    80-100: critical                          │
                  └──────────────────────────────────────────────┘
```

---

## Deployment Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     PRODUCTION ENVIRONMENT                    │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              LOAD BALANCER / NGINX                      │ │
│  │  - SSL Termination                                      │ │
│  │  - Static file serving (frontend)                       │ │
│  │  - Reverse proxy to backend                             │ │
│  │  - WebSocket proxy                                      │ │
│  └──────────────┬─────────────────────────────────────────┘ │
│                 │                                            │
│  ┌──────────────▼─────────────────────────────────────────┐ │
│  │         BACKEND INSTANCES (Multiple)                    │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │ │
│  │  │  Backend 1   │  │  Backend 2   │  │  Backend N   │ │ │
│  │  │  (Worker 1-4)│  │  (Worker 1-4)│  │  (Worker 1-4)│ │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘ │ │
│  └──────────────┬─────────────────────────────────────────┘ │
│                 │                                            │
│  ┌──────────────┴─────────────────────────────────────────┐ │
│  │              DATABASE LAYER                             │ │
│  │  ┌──────────────┐              ┌──────────────┐        │ │
│  │  │  PostgreSQL  │              │    Redis     │        │ │
│  │  │  (Primary)   │              │   (Cache)    │        │ │
│  │  │              │              │              │        │ │
│  │  │  ┌────────┐  │              │  ┌────────┐  │        │ │
│  │  │  │ Replica│  │              │  │ Replica│  │        │ │
│  │  │  └────────┘  │              │  └────────┘  │        │ │
│  │  └──────────────┘              └──────────────┘        │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              EXTERNAL SERVICES                          │ │
│  │  - SendGrid (Email)                                     │ │
│  │  - Twilio (SMS)                                         │ │
│  │  - Monitoring (Prometheus/Grafana)                      │ │
│  │  - Logging (ELK Stack)                                  │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

---

## Component Interaction Diagram

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       │ HTTP Request
       ▼
┌─────────────────────────────────────────────────────────┐
│              MAIN.PY (FastAPI Router)                   │
│                                                         │
│  @app.post("/api/trades")                              │
│  async def create_trade(...)                           │
└──────┬───────────────────────────────────────────────────┘
       │
       ├─► auth.py: get_current_active_user()
       │   └─► Validates JWT token
       │
       ├─► database.py: get_db()
       │   └─► Provides database session
       │
       ├─► fraud_detector.py: predict_fraud()
       │   ├─► engineer_features()
       │   ├─► check_rule_based_fraud()
       │   ├─► ML model predictions
       │   └─► Calculate risk score
       │
       ├─► database.py: INSERT INTO trades
       │   └─► Save trade record
       │
       ├─► database.py: INSERT INTO fraud_alerts
       │   └─► Create alert if fraud detected
       │
       ├─► websocket_manager.py: broadcast_alert()
       │   └─► Send real-time alert
       │
       ├─► notification_service.py: send_fraud_alert()
       │   └─► Send email/SMS/webhook
       │
       └─► redis_cache.py: cache_prediction()
           └─► Cache result for performance
```

---

## Cache Strategy

```
┌─────────────────────────────────────────────────────────┐
│              API REQUEST                                │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
        ┌────────────────┐
        │  Check Cache?  │
        └────┬───────┬───┘
             │       │
        YES  │       │  NO
             │       │
             ▼       ▼
    ┌────────────┐  ┌────────────────────┐
    │  Redis     │  │  Execute Query     │
    │  Cache Hit │  │  Process Request   │
    │            │  │                    │
    │  Return    │  │  Generate Response │
    │  Cached    │  └─────────┬──────────┘
    │  Data      │            │
    └────────────┘            │
                              ▼
                     ┌────────────────┐
                     │  Cache Result  │
                     │  (Set TTL)     │
                     └────────┬───────┘
                              │
                              ▼
                     ┌────────────────┐
                     │  Return Data   │
                     └────────────────┘

Cache TTLs:
- Predictions: 300s (5 min)
- Dashboard Stats: 60s (1 min)
- User Behavior: 120s (2 min)
- Trends: 300s (5 min)
- Alerts: 30s (30 sec)
```

---

## Error Handling Flow

```
┌─────────────────────────────────────────────────────────┐
│              API REQUEST                                │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
        ┌────────────────┐
        │  Validate      │
        │  Authentication│
        └────┬───────┬───┘
             │       │
        PASS │       │  FAIL
             │       │
             ▼       ▼
    ┌────────────┐  ┌──────────────────┐
    │  Validate  │  │  Return 401      │
    │  Input     │  │  Unauthorized    │
    └────┬───────┘  └──────────────────┘
         │
    PASS │  FAIL
         │
         ▼       ▼
┌────────────┐  ┌──────────────────┐
│  Execute   │  │  Return 422      │
│  Business  │  │  Validation Error│
│  Logic     │  └──────────────────┘
└────┬───────┘
     │
SUCCESS│  ERROR
     │
     ▼       ▼
┌─────────┐  ┌────────────────────────┐
│ Return  │  │  Try-Catch Block       │
│ 200 OK  │  │                        │
│ + Data  │  ├─► Log Error            │
└─────────┘  ├─► Return 500           │
             │  Internal Server Error │
             │  + Error Detail        │
             └────────────────────────┘
```

---

These diagrams provide a comprehensive visual representation of the system architecture, data flows, and component interactions. Use them to understand how different parts of the system work together.

