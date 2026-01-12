# Trading Fraud Detection System - Deployment Guide

## 📚 Table of Contents
1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Docker Deployment](#docker-deployment)
4. [Production Deployment](#production-deployment)
5. [Configuration](#configuration)
6. [Database Setup](#database-setup)
7. [Model Training](#model-training)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software
- **Python 3.11+** (for local development)
- **PostgreSQL 15+** (or use Docker)
- **Redis 7+** (optional, for caching)
- **Node.js 18+** (if building frontend assets, currently not required)
- **Docker & Docker Compose** (for containerized deployment)
- **Git** (for cloning repository)

### System Requirements
- **RAM**: Minimum 4GB, Recommended 8GB+
- **CPU**: 2+ cores recommended
- **Disk**: 5GB+ free space
- **OS**: Windows, Linux, or macOS

---

## Local Development Setup

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd trading-fraud-detection
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 4: Set Up Database

#### Option A: Local PostgreSQL
1. Install PostgreSQL 15+
2. Create database:
```sql
CREATE DATABASE fraud_detection;
CREATE USER postgres WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE fraud_detection TO postgres;
```

3. Run schema:
```bash
psql -U postgres -d fraud_detection -f ../schema.sql
```

#### Option B: Docker PostgreSQL
```bash
docker run -d \
  --name fraud-detection-db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=fraud_detection \
  -p 5432:5432 \
  postgres:15-alpine

# Wait for database to start, then run schema
psql -h localhost -U postgres -d fraud_detection -f schema.sql
```

### Step 5: Configure Environment Variables

Create `.env` file in `backend/` directory:
```env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/fraud_detection

# Redis (Optional)
REDIS_URL=redis://localhost:6379

# JWT
SECRET_KEY=your-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application
DEBUG=True
API_HOST=0.0.0.0
API_PORT=8000

# Model Path (relative to backend/)
MODEL_PATH=../models/

# Notification Services (Optional)
EMAIL_ENABLED=False
SMS_ENABLED=False
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=
```

### Step 6: Create Admin User
```bash
# Windows
cd backend
python create_admin.py

# Linux/macOS
cd backend
python3 create_admin.py
```

Or use the API:
```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@example.com",
    "password": "admin123",
    "role": "admin"
  }'
```

### Step 7: Train ML Models (Optional but Recommended)

```bash
# Start backend first (see Step 8)
# Then in another terminal:

curl -X POST "http://localhost:8000/api/model/train" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Or use Python script:
cd backend
python -c "from app.fraud_detector import FraudDetector; fd = FraudDetector(); fd.train_models()"
```

**Note:** Models need training data in the database. You can:
1. Generate test data using `data_generator.py`
2. Import real trading data
3. Use the API to create trades (which will generate training data over time)

### Step 8: Start Backend Server

```bash
# Windows
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Linux/macOS
cd backend
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the provided script:
```bash
# Windows
start_backend.bat

# Linux/macOS (create similar script)
./start_backend.sh
```

Backend will be available at: `http://localhost:8000`
API Documentation: `http://localhost:8000/docs`

### Step 9: Start Frontend (Optional)

The frontend is static HTML/JS. You can:

#### Option A: Use Simple HTTP Server
```bash
# Python
cd frontend
python -m http.server 3000

# Node.js
cd frontend
npx serve -p 3000
```

#### Option B: Use Nginx (Production)
See Production Deployment section.

#### Option C: Open Directly
Open `frontend/dashboard.html` in browser (some features may not work due to CORS).

### Step 10: Verify Installation

1. **Check Health:**
```bash
curl http://localhost:8000/health
```

2. **Test Authentication:**
```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

3. **Access API Docs:**
Open `http://localhost:8000/docs` in browser.

---

## Docker Deployment

### Quick Start with Docker Compose

1. **Clone and Navigate:**
```bash
git clone <repository-url>
cd trading-fraud-detection
```

2. **Create `.env` file** (optional, uses defaults otherwise):
```env
DATABASE_URL=postgresql://postgres:password@postgres:5432/fraud_detection
REDIS_URL=redis://redis:6379
SECRET_KEY=your-secret-key-change-this-in-production
```

3. **Start Services:**
```bash
docker-compose up -d
```

This will start:
- PostgreSQL database (port 5432)
- Redis cache (port 6379)
- Backend API (port 8000)
- Nginx frontend server (port 80)

4. **Initialize Database:**
```bash
# Wait for database to be ready
docker-compose exec postgres psql -U postgres -d fraud_detection -f /docker-entrypoint-initdb.d/schema.sql

# Or copy schema and run manually
docker cp schema.sql fraud-detection-db:/tmp/
docker-compose exec postgres psql -U postgres -d fraud_detection -f /tmp/schema.sql
```

5. **Create Admin User:**
```bash
docker-compose exec backend python create_admin.py
```

6. **Access Application:**
- Frontend: `http://localhost`
- Backend API: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`

### Docker Compose Configuration

The `docker-compose.yml` file defines:
- **postgres**: PostgreSQL 15 database
- **redis**: Redis 7 cache
- **backend**: FastAPI application
- **nginx**: Web server for frontend

### Building Custom Images

```bash
# Build backend image
docker build -t fraud-detection-backend .

# Build and start with docker-compose
docker-compose build
docker-compose up -d
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f postgres
```

### Stopping Services

```bash
# Stop services
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop and remove containers + volumes (⚠️ deletes data)
docker-compose down -v
```

---

## Production Deployment

### Prerequisites for Production
- Domain name (optional but recommended)
- SSL certificate (for HTTPS)
- Production PostgreSQL database
- Production Redis instance (recommended)
- Reverse proxy (Nginx recommended)

### Security Checklist
- [ ] Change `SECRET_KEY` to a strong random string
- [ ] Use strong database passwords
- [ ] Enable HTTPS/SSL
- [ ] Configure CORS properly (restrict origins)
- [ ] Set `DEBUG=False`
- [ ] Use environment variables for secrets
- [ ] Enable firewall rules
- [ ] Set up monitoring and logging
- [ ] Regular backups of database
- [ ] Rate limiting (implement if needed)

### Production Environment Variables

Create `.env` file:
```env
# Database (use connection pooler in production)
DATABASE_URL=postgresql://user:password@db-host:5432/fraud_detection

# Redis
REDIS_URL=redis://redis-host:6379/0

# JWT (MUST CHANGE)
SECRET_KEY=<generate-strong-random-key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application
DEBUG=False
API_HOST=0.0.0.0
API_PORT=8000

# CORS (restrict to your domain)
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Model Path
MODEL_PATH=/app/models/

# Notification Services
EMAIL_ENABLED=True
SMS_ENABLED=True
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE_NUMBER=+1234567890
SENDGRID_API_KEY=your_sendgrid_key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
```

### Nginx Configuration

Create `/etc/nginx/sites-available/fraud-detection`:
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    # Frontend
    location / {
        root /path/to/trading-fraud-detection/frontend;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # API Docs
    location /docs {
        proxy_pass http://localhost:8000;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/fraud-detection /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Process Manager (Systemd)

Create `/etc/systemd/system/fraud-detection.service`:
```ini
[Unit]
Description=Trading Fraud Detection API
After=network.target postgresql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/trading-fraud-detection/backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable fraud-detection
sudo systemctl start fraud-detection
sudo systemctl status fraud-detection
```

### Database Backups

```bash
# Backup
pg_dump -U postgres fraud_detection > backup_$(date +%Y%m%d).sql

# Restore
psql -U postgres fraud_detection < backup_20240115.sql
```

Set up automated backups with cron:
```bash
# Add to crontab
0 2 * * * pg_dump -U postgres fraud_detection > /backups/fraud_detection_$(date +\%Y\%m\%d).sql
```

---

## Configuration

### Application Configuration

Configuration is managed through:
1. Environment variables (highest priority)
2. `.env` file in `backend/` directory
3. Default values in `backend/app/config.py`

### Key Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://postgres:password@localhost:5432/fraud_detection` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379` | Redis connection string |
| `SECRET_KEY` | `your-secret-key-change-this-in-production` | JWT secret key (MUST CHANGE) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT token expiration time |
| `DEBUG` | `False` | Debug mode (set to `False` in production) |
| `MODEL_PATH` | `models/` | Path to ML models directory |
| `ALLOWED_ORIGINS` | `*` | CORS allowed origins (restrict in production) |

### Fraud Detection Thresholds

Configured in `backend/app/config.py` or `backend/app/fraud_detector.py`:

| Threshold | Default | Description |
|-----------|---------|-------------|
| `volume_spike_multiplier` | `4.0` | Multiplier for volume spike detection |
| `rapid_trade_window` | `120` | Seconds window for rapid trading |
| `rapid_trade_count` | `8` | Number of trades in window to trigger |
| `wash_trade_window` | `300` | Seconds window for wash trading |
| `unusual_hour_start` | `20` | Start hour (24h) for unusual timing |
| `unusual_hour_end` | `6` | End hour (24h) for unusual timing |
| `alert_threshold` | `70` | Risk score threshold for alerts |

---

## Database Setup

### Initial Schema

Run the provided schema:
```bash
psql -U postgres -d fraud_detection -f schema.sql
```

This creates:
- 4 tables: `users`, `stocks`, `trades`, `fraud_alerts`
- 3 views: `high_risk_alerts`, `user_stats`, `daily_summary`
- 11 indexes for performance
- Seed data (10 stocks, 1 admin user)

### Database Migrations

Currently, the project uses a static schema. For production:
1. Consider using Alembic for migrations
2. Version control schema changes
3. Test migrations on staging first

### Performance Tuning

For high-volume deployments:

```sql
-- Increase connection pool
-- In postgresql.conf:
max_connections = 200

-- Add indexes for common queries
CREATE INDEX CONCURRENTLY idx_trades_user_timestamp 
ON trades(user_id, timestamp DESC);

-- Analyze tables regularly
ANALYZE trades;
ANALYZE fraud_alerts;
```

---

## Model Training

### Initial Training

Before the system can detect fraud, ML models must be trained:

1. **Collect Training Data:**
   - Generate test data using `data_generator.py`
   - Import real trading data
   - Use API to create trades over time

2. **Train Models:**
```bash
# Via API (requires admin token)
curl -X POST "http://localhost:8000/api/model/train" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# Via Python script
cd backend
python -c "from app.fraud_detector import FraudDetector; fd = FraudDetector(); fd.train_models()"
```

3. **Verify Models:**
```bash
curl -X GET "http://localhost:8000/api/model/status" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Retraining

Models should be retrained periodically:
- When new patterns emerge
- After significant data volume increases
- When accuracy degrades
- Recommended: Weekly or monthly

### Model Storage

Trained models are saved in `models/` directory:
- `isolation_forest_v2.pkl`
- `random_forest_v2.pkl`
- `gradient_boost_v2.pkl`
- `scaler_v2.pkl`
- `feature_names_v2.pkl`

**Backup these files** for production deployments.

---

## Troubleshooting

### Common Issues

#### 1. Database Connection Failed
**Symptoms:** `database: unhealthy` in health check

**Solutions:**
- Verify PostgreSQL is running: `pg_isready`
- Check connection string in `.env`
- Verify database exists: `psql -l`
- Check firewall/network settings
- Review PostgreSQL logs

#### 2. Models Not Loading
**Symptoms:** `model_loaded: false` in health check

**Solutions:**
- Check `MODEL_PATH` in configuration
- Verify model files exist in `models/` directory
- Train models if missing
- Check file permissions

#### 3. Redis Connection Failed
**Symptoms:** `redis: not_configured` in health check

**Solutions:**
- Redis is optional - system works without it
- Verify Redis is running: `redis-cli ping`
- Check `REDIS_URL` in configuration
- System will continue without caching

#### 4. CORS Errors in Frontend
**Symptoms:** API requests blocked by browser

**Solutions:**
- Configure `ALLOWED_ORIGINS` in backend
- Use reverse proxy (Nginx) in production
- Check browser console for specific errors

#### 5. WebSocket Connection Failed
**Symptoms:** Real-time updates not working

**Solutions:**
- Check WebSocket endpoint: `ws://localhost:8000/ws`
- Verify firewall allows WebSocket connections
- Check browser console for errors
- Ensure proxy supports WebSocket upgrades

#### 6. Authentication Errors
**Symptoms:** `401 Unauthorized` errors

**Solutions:**
- Verify token is included in Authorization header
- Check token expiration (default 30 minutes)
- Re-login to get new token
- Verify `SECRET_KEY` hasn't changed

#### 7. High Memory Usage
**Symptoms:** System running slowly, memory errors

**Solutions:**
- Reduce number of uvicorn workers
- Implement connection pooling limits
- Monitor Redis memory usage
- Consider scaling horizontally

### Logs

#### Backend Logs
```bash
# Direct uvicorn output
# Check terminal where uvicorn is running

# Systemd service logs
sudo journalctl -u fraud-detection -f

# Docker logs
docker-compose logs -f backend
```

#### Database Logs
```bash
# PostgreSQL logs location varies by OS:
# Linux: /var/log/postgresql/
# macOS: /usr/local/var/log/
# Check postgresql.conf for log_directory
```

#### Redis Logs
```bash
# Redis logs
redis-cli INFO

# Docker logs
docker-compose logs -f redis
```

### Performance Monitoring

Monitor key metrics:
- API response times
- Database query performance
- Memory usage
- CPU usage
- WebSocket connections
- Cache hit rates

Use tools like:
- Prometheus + Grafana
- Application Performance Monitoring (APM)
- Database query analyzers

---

## Additional Resources

- **API Documentation**: `http://localhost:8000/docs`
- **Project README**: `README.md`
- **Architecture Documentation**: `PROJECT_EXPLANATION.md`
- **Schema Documentation**: `schema.sql`

---

## Support

For deployment issues:
1. Check logs for detailed error messages
2. Review this guide's troubleshooting section
3. Verify all prerequisites are met
4. Check system resources (memory, disk, CPU)
5. Review configuration files

For application issues, refer to the main project documentation.

