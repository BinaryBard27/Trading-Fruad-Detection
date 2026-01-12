-- ============================================
-- FRAUD DETECTION SYSTEM - DATABASE SCHEMA
-- ============================================

-- Connect to database
\c fraud_detection;

-- ============================================
-- TABLE 1: users
-- ============================================
DROP TABLE IF EXISTS users CASCADE;

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255),
    role VARCHAR(20) DEFAULT 'user' CHECK (role IN ('user', 'analyst', 'admin')),
    account_created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    typical_order_size DECIMAL(12, 2) DEFAULT 1000.00,
    typical_daily_trades INT DEFAULT 5,
    risk_profile VARCHAR(20) DEFAULT 'medium' CHECK (risk_profile IN ('low', 'medium', 'high')),
    is_active BOOLEAN DEFAULT TRUE
);

-- ============================================
-- TABLE 2: stocks
-- ============================================
DROP TABLE IF EXISTS stocks CASCADE;

CREATE TABLE stocks (
    stock_id SERIAL PRIMARY KEY,
    symbol VARCHAR(10) UNIQUE NOT NULL,
    company_name VARCHAR(255) NOT NULL,
    sector VARCHAR(100),
    current_price DECIMAL(12, 2) NOT NULL
);

-- ============================================
-- TABLE 3: trades
-- ============================================
DROP TABLE IF EXISTS trades CASCADE;

CREATE TABLE trades (
    trade_id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    stock_id INT NOT NULL REFERENCES stocks(stock_id) ON DELETE CASCADE,
    trade_type VARCHAR(10) NOT NULL CHECK (trade_type IN ('BUY', 'SELL')),
    quantity INT NOT NULL CHECK (quantity > 0),
    price DECIMAL(12, 2) NOT NULL CHECK (price > 0),
    total_value DECIMAL(12, 2) GENERATED ALWAYS AS (quantity * price) STORED,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_fraudulent BOOLEAN DEFAULT FALSE,
    fraud_type VARCHAR(50)
);

-- ============================================
-- TABLE 4: fraud_alerts
-- ============================================
DROP TABLE IF EXISTS fraud_alerts CASCADE;

CREATE TABLE fraud_alerts (
    alert_id SERIAL PRIMARY KEY,
    trade_id INT NOT NULL REFERENCES trades(trade_id) ON DELETE CASCADE,
    risk_score DECIMAL(5, 2) NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    detected_patterns JSONB,
    alert_level VARCHAR(20) NOT NULL CHECK (alert_level IN ('low', 'medium', 'high', 'critical')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed BOOLEAN DEFAULT FALSE,
    reviewer_notes TEXT,
    reviewed_by INT REFERENCES users(user_id),
    reviewed_at TIMESTAMP
);

-- ============================================
-- INDEXES FOR PERFORMANCE
-- ============================================
CREATE INDEX idx_trades_user_id ON trades(user_id);
CREATE INDEX idx_trades_stock_id ON trades(stock_id);
CREATE INDEX idx_trades_timestamp ON trades(timestamp DESC);
CREATE INDEX idx_trades_fraudulent ON trades(is_fraudulent);
CREATE INDEX idx_trades_fraud_type ON trades(fraud_type);

CREATE INDEX idx_alerts_trade_id ON fraud_alerts(trade_id);
CREATE INDEX idx_alerts_risk_score ON fraud_alerts(risk_score DESC);
CREATE INDEX idx_alerts_alert_level ON fraud_alerts(alert_level);
CREATE INDEX idx_alerts_created_at ON fraud_alerts(created_at DESC);
CREATE INDEX idx_alerts_reviewed ON fraud_alerts(reviewed);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);

-- ============================================
-- VIEWS FOR ANALYTICS
-- ============================================

-- View 1: High-risk alerts
CREATE OR REPLACE VIEW high_risk_alerts AS
SELECT 
    a.alert_id,
    a.trade_id,
    u.username,
    u.email,
    s.symbol,
    s.company_name,
    t.trade_type,
    t.quantity,
    t.price,
    t.total_value,
    a.risk_score,
    a.detected_patterns,
    a.alert_level,
    t.timestamp as trade_time,
    a.created_at as alert_time,
    a.reviewed
FROM fraud_alerts a
JOIN trades t ON a.trade_id = t.trade_id
JOIN users u ON t.user_id = u.user_id
JOIN stocks s ON t.stock_id = s.stock_id
WHERE a.risk_score >= 70
ORDER BY a.created_at DESC;

-- View 2: User statistics
CREATE OR REPLACE VIEW user_stats AS
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.risk_profile,
    u.typical_order_size,
    u.typical_daily_trades,
    COUNT(t.trade_id) as total_trades,
    SUM(CASE WHEN t.trade_type = 'BUY' THEN 1 ELSE 0 END) as buy_trades,
    SUM(CASE WHEN t.trade_type = 'SELL' THEN 1 ELSE 0 END) as sell_trades,
    COALESCE(SUM(t.total_value), 0) as total_volume,
    COALESCE(AVG(t.total_value), 0) as avg_trade_size,
    COUNT(DISTINCT t.stock_id) as unique_stocks,
    COUNT(CASE WHEN t.is_fraudulent THEN 1 END) as fraudulent_trades,
    MAX(t.timestamp) as last_trade_date
FROM users u
LEFT JOIN trades t ON u.user_id = t.user_id
GROUP BY u.user_id, u.username, u.email, u.risk_profile, u.typical_order_size, u.typical_daily_trades;

-- View 3: Daily summary
CREATE OR REPLACE VIEW daily_summary AS
SELECT 
    DATE(timestamp) as trade_date,
    COUNT(*) as total_trades,
    SUM(total_value) as total_volume,
    AVG(total_value) as avg_trade_size,
    COUNT(DISTINCT user_id) as active_users,
    COUNT(DISTINCT stock_id) as stocks_traded,
    COUNT(CASE WHEN is_fraudulent THEN 1 END) as fraudulent_trades,
    ROUND(100.0 * COUNT(CASE WHEN is_fraudulent THEN 1 END) / NULLIF(COUNT(*), 0), 2) as fraud_percentage
FROM trades
GROUP BY DATE(timestamp)
ORDER BY trade_date DESC;

-- ============================================
-- INSERT SEED DATA
-- ============================================

-- Insert stocks
INSERT INTO stocks (symbol, company_name, sector, current_price) VALUES
('AAPL', 'Apple Inc.', 'Technology', 178.50),
('GOOGL', 'Alphabet Inc.', 'Technology', 142.30),
('MSFT', 'Microsoft Corporation', 'Technology', 378.90),
('TSLA', 'Tesla Inc.', 'Automotive', 242.80),
('AMZN', 'Amazon.com Inc.', 'E-commerce', 178.25),
('JPM', 'JPMorgan Chase & Co.', 'Finance', 198.45),
('BAC', 'Bank of America Corp', 'Finance', 36.75),
('NVDA', 'NVIDIA Corporation', 'Technology', 495.20),
('META', 'Meta Platforms Inc.', 'Technology', 512.35),
('NFLX', 'Netflix Inc.', 'Entertainment', 485.60);

-- Insert admin user (password: admin123)
INSERT INTO users (username, email, password_hash, role, typical_order_size, typical_daily_trades, risk_profile) VALUES
('admin', 'admin@frauddetection.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIjdRQvW2u', 'admin', 50000.00, 20, 'high');

-- ============================================
-- SUMMARY
-- ============================================
DO $$
DECLARE
    user_count INT;
    stock_count INT;
    trade_count INT;
BEGIN
    SELECT COUNT(*) INTO user_count FROM users;
    SELECT COUNT(*) INTO stock_count FROM stocks;
    SELECT COUNT(*) INTO trade_count FROM trades;
    
    RAISE NOTICE '╔════════════════════════════════════════╗';
    RAISE NOTICE '║   DATABASE SCHEMA CREATED ✓            ║';
    RAISE NOTICE '╠════════════════════════════════════════╣';
    RAISE NOTICE '║  Tables: 4 (users, stocks, trades,     ║';
    RAISE NOTICE '║           fraud_alerts)                ║';
    RAISE NOTICE '║  Views: 3                              ║';
    RAISE NOTICE '║  Indexes: 11                           ║';
    RAISE NOTICE '╠════════════════════════════════════════╣';
    RAISE NOTICE '║  Seed Data:                            ║';
    RAISE NOTICE '║    Users: % (1 admin)                 ║', user_count;
    RAISE NOTICE '║    Stocks: %                          ║', stock_count;
    RAISE NOTICE '║    Trades: % (ready for generation)   ║', trade_count;
    RAISE NOTICE '╚════════════════════════════════════════╝';
END $$;
