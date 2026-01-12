# Trading Fraud Detection API - Complete Documentation

## 📚 Table of Contents
1. [Base Information](#base-information)
2. [Authentication](#authentication)
3. [Endpoints](#endpoints)
   - [Health Check](#health-check)
   - [Authentication](#authentication-endpoints)
   - [Trades](#trades)
   - [Alerts](#alerts)
   - [Users](#users)
   - [Stocks](#stocks)
   - [Dashboard](#dashboard)
   - [Model Management](#model-management)
   - [Fraud Analysis](#fraud-analysis)
   - [WebSocket](#websocket)
   - [Cache Management](#cache-management)

---

## Base Information

### Base URL
```
http://localhost:8000
```

### API Documentation
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Authentication
Most endpoints require JWT authentication. Include the token in the Authorization header:
```
Authorization: Bearer <your_access_token>
```

### Response Format
- **Success**: JSON object with data
- **Error**: JSON object with `detail` field containing error message

### Status Codes
- `200 OK` - Successful request
- `201 Created` - Resource created
- `400 Bad Request` - Invalid input
- `401 Unauthorized` - Missing or invalid token
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

---

## Authentication

### How It Works
1. Register a user or login to get an access token
2. Include the token in the `Authorization` header for protected endpoints
3. Token expires after 30 minutes (configurable)

### Token Format
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

---

## Endpoints

## Health Check

### GET `/`
Get API information

**No authentication required**

**Response:**
```json
{
  "message": "Trading Fraud Detection API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

---

### GET `/health`
System health check

**No authentication required**

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "database": "healthy",
  "redis": "not_configured",
  "model_loaded": true
}
```

**Status Values:**
- `healthy` - All systems operational
- `degraded` - Some systems unavailable but API functional

---

## Authentication Endpoints

### POST `/api/auth/register`
Register a new user

**No authentication required**

**Request Body:**
```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "securepassword123",
  "role": "user"
}
```

**Role Options:** `user`, `analyst`, `admin`

**Response:**
```json
{
  "success": true,
  "message": "User registered successfully",
  "data": {
    "user_id": 1,
    "username": "johndoe"
  }
}
```

---

### POST `/api/auth/login`
Login and get access token

**No authentication required**

**Request Body (form-data):**
```
username: johndoe
password: securepassword123
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Error Responses:**
- `401 Unauthorized` - Invalid credentials

---

### GET `/api/auth/me`
Get current user information

**Authentication:** Required

**Response:**
```json
{
  "user_id": 1,
  "username": "johndoe",
  "email": "john@example.com",
  "role": "user",
  "typical_order_size": 10000.0,
  "typical_daily_trades": 5,
  "risk_profile": "medium",
  "is_active": true,
  "account_created_at": "2024-01-01T00:00:00"
}
```

---

## Trades

### POST `/api/trades`
Create a new trade and analyze for fraud

**Authentication:** Required

**Request Body:**
```json
{
  "user_id": 1,
  "stock_id": 1,
  "trade_type": "BUY",
  "quantity": 100,
  "price": 150.50
}
```

**Trade Type:** `BUY` or `SELL`

**Response:**
```json
{
  "trade_id": 123,
  "is_fraud": false,
  "risk_score": 25.5,
  "ml_score": 0.15,
  "alert_level": "low",
  "detected_patterns": {
    "wash_trading": false,
    "volume_spike": false,
    "unusual_timing": false,
    "rapid_trading": false
  },
  "explanation": "Trade appears normal based on user history",
  "timestamp": "2024-01-15T10:30:00",
  "processing_time_ms": 45.23
}
```

**Alert Levels:** `low`, `medium`, `high`, `critical`

**Note:** If fraud is detected (risk_score >= 40), an alert is automatically created and broadcast via WebSocket.

---

### GET `/api/trades`
Get list of trades with filters

**Authentication:** Required

**Query Parameters:**
- `skip` (int, default: 0) - Number of records to skip
- `limit` (int, default: 50, max: 100) - Number of records to return
- `user_id` (int, optional) - Filter by user ID
- `is_fraudulent` (bool, optional) - Filter by fraud status

**Example:**
```
GET /api/trades?skip=0&limit=50&is_fraudulent=true
```

**Response:**
```json
[
  {
    "trade_id": 123,
    "user_id": 1,
    "stock_id": 1,
    "trade_type": "BUY",
    "quantity": 100,
    "price": 150.50,
    "total_value": 15050.0,
    "timestamp": "2024-01-15T10:30:00",
    "is_fraudulent": false,
    "fraud_type": null,
    "username": "johndoe",
    "stock_symbol": "AAPL"
  }
]
```

---

### GET `/api/trades/{trade_id}`
Get a specific trade by ID

**Authentication:** Required

**Path Parameters:**
- `trade_id` (int) - Trade ID

**Response:**
```json
{
  "trade_id": 123,
  "user_id": 1,
  "stock_id": 1,
  "trade_type": "BUY",
  "quantity": 100,
  "price": 150.50,
  "total_value": 15050.0,
  "timestamp": "2024-01-15T10:30:00",
  "is_fraudulent": false,
  "fraud_type": null,
  "username": "johndoe",
  "email": "john@example.com",
  "stock_symbol": "AAPL",
  "company_name": "Apple Inc."
}
```

**Error Responses:**
- `404 Not Found` - Trade not found

---

## Alerts

### GET `/api/alerts`
Get fraud alerts with filters

**Authentication:** Required

**Query Parameters:**
- `skip` (int, default: 0) - Number of records to skip
- `limit` (int, default: 50, max: 100) - Number of records to return
- `alert_level` (string, optional) - Filter by alert level (`low`, `medium`, `high`, `critical`)
- `reviewed` (bool, optional) - Filter by review status

**Example:**
```
GET /api/alerts?skip=0&limit=50&alert_level=high&reviewed=false
```

**Response:**
```json
[
  {
    "alert_id": 1,
    "trade_id": 123,
    "risk_score": 85.5,
    "detected_patterns": {
      "wash_trading": true,
      "volume_spike": true,
      "unusual_timing": false,
      "rapid_trading": true
    },
    "alert_level": "high",
    "created_at": "2024-01-15T10:30:00",
    "reviewed": false,
    "reviewer_notes": null,
    "user_id": 1,
    "stock_id": 1,
    "trade_type": "BUY",
    "quantity": 1000,
    "price": 150.50,
    "total_value": 150500.0,
    "trade_timestamp": "2024-01-15T10:30:00",
    "username": "johndoe",
    "email": "john@example.com",
    "stock_symbol": "AAPL",
    "company_name": "Apple Inc."
  }
]
```

---

### GET `/api/alerts/{alert_id}`
Get a specific alert by ID

**Authentication:** Required

**Path Parameters:**
- `alert_id` (int) - Alert ID

**Response:**
```json
{
  "alert_id": 1,
  "trade_id": 123,
  "risk_score": 85.5,
  "detected_patterns": {
    "wash_trading": true,
    "volume_spike": true,
    "unusual_timing": false,
    "rapid_trading": true
  },
  "alert_level": "high",
  "created_at": "2024-01-15T10:30:00",
  "reviewed": false,
  "reviewer_notes": null,
  "reviewed_by": null,
  "reviewed_at": null,
  "user_id": 1,
  "stock_id": 1,
  "trade_type": "BUY",
  "quantity": 1000,
  "price": 150.50,
  "total_value": 150500.0,
  "trade_timestamp": "2024-01-15T10:30:00",
  "username": "johndoe",
  "email": "john@example.com",
  "stock_symbol": "AAPL",
  "company_name": "Apple Inc."
}
```

**Error Responses:**
- `404 Not Found` - Alert not found

---

### PUT `/api/alerts/{alert_id}`
Update an alert (mark as reviewed)

**Authentication:** Required

**Path Parameters:**
- `alert_id` (int) - Alert ID

**Request Body:**
```json
{
  "reviewed": true,
  "reviewer_notes": "Verified as false positive"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Alert updated successfully"
}
```

**Note:** The `reviewed_by` and `reviewed_at` fields are automatically set based on the current user.

---

## Users

### GET `/api/users`
Get list of users

**Authentication:** Required

**Query Parameters:**
- `skip` (int, default: 0) - Number of records to skip
- `limit` (int, default: 50, max: 100) - Number of records to return

**Response:**
```json
[
  {
    "user_id": 1,
    "username": "johndoe",
    "email": "john@example.com",
    "role": "user",
    "typical_order_size": 10000.0,
    "typical_daily_trades": 5,
    "risk_profile": "medium",
    "is_active": true,
    "account_created_at": "2024-01-01T00:00:00"
  }
]
```

---

### GET `/api/users/{user_id}`
Get a specific user by ID

**Authentication:** Required

**Path Parameters:**
- `user_id` (int) - User ID

**Response:**
```json
{
  "user_id": 1,
  "username": "johndoe",
  "email": "john@example.com",
  "role": "user",
  "typical_order_size": 10000.0,
  "typical_daily_trades": 5,
  "risk_profile": "medium",
  "is_active": true,
  "account_created_at": "2024-01-01T00:00:00"
}
```

**Error Responses:**
- `404 Not Found` - User not found

---

### GET `/api/users/{user_id}/behavior`
Get user trading behavior statistics

**Authentication:** Required

**Path Parameters:**
- `user_id` (int) - User ID

**Response:**
```json
{
  "user_id": 1,
  "username": "johndoe",
  "total_trades": 150,
  "buy_trades": 80,
  "sell_trades": 70,
  "total_volume": 1500000.0,
  "avg_trade_size": 10000.0,
  "unique_stocks": 25,
  "fraudulent_trades": 5,
  "last_trade_date": "2024-01-15T10:30:00",
  "risk_assessment": "medium_risk"
}
```

**Risk Assessment Values:** `low_risk`, `medium_risk`, `high_risk`

**Error Responses:**
- `404 Not Found` - User not found

---

## Stocks

### GET `/api/stocks`
Get list of stocks

**No authentication required**

**Query Parameters:**
- `skip` (int, default: 0) - Number of records to skip
- `limit` (int, default: 50, max: 100) - Number of records to return
- `sector` (string, optional) - Filter by sector

**Example:**
```
GET /api/stocks?sector=Technology
```

**Response:**
```json
[
  {
    "stock_id": 1,
    "symbol": "AAPL",
    "company_name": "Apple Inc.",
    "sector": "Technology",
    "current_price": 178.50
  }
]
```

---

### GET `/api/stocks/{stock_id}`
Get a specific stock by ID

**No authentication required**

**Path Parameters:**
- `stock_id` (int) - Stock ID

**Response:**
```json
{
  "stock_id": 1,
  "symbol": "AAPL",
  "company_name": "Apple Inc.",
  "sector": "Technology",
  "current_price": 178.50
}
```

**Error Responses:**
- `404 Not Found` - Stock not found

---

## Dashboard

### GET `/api/dashboard/stats`
Get dashboard statistics

**Authentication:** Required

**Response:**
```json
{
  "total_trades": 1000,
  "total_alerts": 50,
  "fraudulent_trades": 25,
  "fraud_rate": 2.5,
  "avg_risk_score": 65.5,
  "alerts_by_level": {
    "low": 10,
    "medium": 20,
    "high": 15,
    "critical": 5
  },
  "recent_alerts": [
    {
      "alert_id": 1,
      "trade_id": 123,
      "risk_score": 85.5,
      "alert_level": "high",
      "created_at": "2024-01-15T10:30:00",
      "trade_type": "BUY",
      "quantity": 1000,
      "price": 150.50,
      "total_value": 150500.0,
      "username": "johndoe",
      "stock_symbol": "AAPL"
    }
  ],
  "model_loaded": true
}
```

---

### GET `/api/dashboard/trends`
Get fraud detection trends over time

**Authentication:** Required

**Query Parameters:**
- `days` (int, default: 30, min: 1, max: 365) - Number of days to analyze

**Example:**
```
GET /api/dashboard/trends?days=60
```

**Response:**
```json
[
  {
    "date": "2024-01-15",
    "total_trades": 100,
    "fraudulent_trades": 5,
    "fraud_rate": 5.0
  },
  {
    "date": "2024-01-16",
    "total_trades": 120,
    "fraudulent_trades": 3,
    "fraud_rate": 2.5
  }
]
```

---

## Model Management

### POST `/api/model/train`
Trigger model retraining

**Authentication:** Required (Admin or Analyst only)

**Response:**
```json
{
  "success": true,
  "message": "Model training started in background",
  "data": {
    "status": "training"
  }
}
```

**Note:** Training runs in the background. Check model status to see when it completes.

**Error Responses:**
- `403 Forbidden` - Admin or analyst access required

---

### GET `/api/model/status`
Get current model status

**Authentication:** Required

**Response:**
```json
{
  "model_loaded": true,
  "scaler_loaded": true,
  "feature_count": 40,
  "thresholds": {
    "volume_spike_multiplier": 4.0,
    "rapid_trade_window": 120,
    "rapid_trade_count": 8,
    "wash_trade_window": 300,
    "unusual_hour_start": 20,
    "unusual_hour_end": 6,
    "extreme_volume_multiplier": 8.0,
    "price_deviation_threshold": 0.05
  }
}
```

---

## Fraud Analysis

### POST `/api/analyze`
Analyze a trade for fraud without saving

**Authentication:** Required

**Request Body:**
```json
{
  "user_id": 1,
  "stock_id": 1,
  "trade_type": "BUY",
  "quantity": 100,
  "price": 150.50,
  "timestamp": "2024-01-15T10:30:00"
}
```

**Response:**
```json
{
  "trade_id": null,
  "is_fraud": false,
  "risk_score": 25.5,
  "ml_score": 0.15,
  "alert_level": "low",
  "detected_patterns": {
    "wash_trading": false,
    "volume_spike": false,
    "unusual_timing": false,
    "rapid_trading": false
  },
  "explanation": "Trade appears normal based on user history",
  "timestamp": "2024-01-15T10:30:00",
  "processing_time_ms": 45.23
}
```

**Note:** This endpoint performs fraud analysis without saving the trade to the database. Use this for testing or pre-validation.

---

## WebSocket

### WebSocket `/ws`
Main WebSocket endpoint for real-time updates

**Authentication:** Not required (but recommended to pass token in query string)

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
```

**Message Types:**

#### Subscribe to Rooms
```json
{
  "type": "subscribe",
  "rooms": ["alerts", "dashboard", "trades"]
}
```

#### Unsubscribe from Rooms
```json
{
  "type": "unsubscribe",
  "rooms": ["trades"]
}
```

#### Ping (Keep-alive)
```json
{
  "type": "ping"
}
```

**Received Messages:**

#### New Alert
```json
{
  "type": "new_alert",
  "alert": {
    "alert_id": 1,
    "trade_id": 123,
    "risk_score": 85.5,
    "alert_level": "high",
    "detected_patterns": {...},
    "username": "johndoe",
    "stock_symbol": "AAPL",
    "created_at": "2024-01-15T10:30:00"
  },
  "timestamp": "2024-01-15T10:30:00"
}
```

#### Connection Established
```json
{
  "type": "connection_established",
  "message": "Connected to Trading Fraud Detection real-time stream",
  "timestamp": "2024-01-15T10:30:00",
  "rooms": ["alerts", "dashboard", "trades"]
}
```

#### Pong (Response to Ping)
```json
{
  "type": "pong",
  "timestamp": "2024-01-15T10:30:00"
}
```

---

### WebSocket `/ws/alerts`
Dedicated WebSocket endpoint for alerts only

Same as `/ws` but automatically subscribes to the `alerts` room.

---

### GET `/api/websocket/stats`
Get WebSocket connection statistics

**Authentication:** Required

**Response:**
```json
{
  "active_connections": 5,
  "rooms": {
    "alerts": 3,
    "dashboard": 2,
    "trades": 1,
    "admin": 0
  },
  "unique_users": 4,
  "total_connections": 10,
  "messages_sent": 150,
  "alerts_broadcast": 25
}
```

---

## Cache Management

### GET `/api/cache/stats`
Get Redis cache statistics

**Authentication:** Required

**Response:**
```json
{
  "redis": {
    "connected": true,
    "keys": 150,
    "used_memory": "2.5M",
    "peak_memory": "3.0M"
  },
  "connected": true
}
```

---

### POST `/api/cache/invalidate`
Invalidate cache

**Authentication:** Required (Admin only)

**Query Parameters:**
- `cache_type` (string, required) - Type of cache to invalidate: `dashboard`, `alerts`, or `all`

**Example:**
```
POST /api/cache/invalidate?cache_type=dashboard
```

**Response:**
```json
{
  "success": true,
  "message": "Cache invalidated: dashboard",
  "data": {
    "keys_deleted": 5
  }
}
```

**Error Responses:**
- `403 Forbidden` - Admin access required
- `400 Bad Request` - Invalid cache type

---

## Example Usage

### Python Example
```python
import requests

BASE_URL = "http://localhost:8000"

# Login
response = requests.post(
    f"{BASE_URL}/api/auth/login",
    data={"username": "admin", "password": "admin123"}
)
token = response.json()["access_token"]

# Create trade
headers = {"Authorization": f"Bearer {token}"}
trade_data = {
    "user_id": 1,
    "stock_id": 1,
    "trade_type": "BUY",
    "quantity": 100,
    "price": 150.50
}
response = requests.post(
    f"{BASE_URL}/api/trades",
    json=trade_data,
    headers=headers
)
result = response.json()
print(f"Risk Score: {result['risk_score']}")
print(f"Is Fraud: {result['is_fraud']}")
```

### JavaScript/TypeScript Example
```javascript
const API_BASE = 'http://localhost:8000';

// Login
const loginResponse = await fetch(`${API_BASE}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  body: 'username=admin&password=admin123'
});
const { access_token } = await loginResponse.json();

// Create trade
const tradeResponse = await fetch(`${API_BASE}/api/trades`, {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    user_id: 1,
    stock_id: 1,
    trade_type: 'BUY',
    quantity: 100,
    price: 150.50
  })
});
const result = await tradeResponse.json();
console.log(`Risk Score: ${result.risk_score}`);
console.log(`Is Fraud: ${result.is_fraud}`);
```

### cURL Example
```bash
# Login
TOKEN=$(curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123" \
  | jq -r '.access_token')

# Create trade
curl -X POST "http://localhost:8000/api/trades" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "stock_id": 1,
    "trade_type": "BUY",
    "quantity": 100,
    "price": 150.50
  }'
```

---

## Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Error message here"
}
```

Common error scenarios:
- **401 Unauthorized**: Token missing, expired, or invalid
- **403 Forbidden**: Insufficient permissions for the requested action
- **404 Not Found**: Requested resource doesn't exist
- **422 Unprocessable Entity**: Validation error (check field details)
- **500 Internal Server Error**: Server-side error (check logs)

---

## Rate Limiting

Currently, there is no rate limiting implemented. For production deployments, consider implementing rate limiting to prevent abuse.

---

## Versioning

Current API version: **1.0.0**

API versioning strategy: TBD (may use URL versioning like `/api/v1/` in future)

---

## Support

For issues or questions:
- Check the API documentation at `/docs`
- Review the project README
- Check system logs for detailed error messages

