"""
backend/app/fraud_detector.py
Enhanced Fraud Detection Engine (v2)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import joblib
from datetime import datetime, timedelta
from app.database import engine
from sqlalchemy import text


class FraudDetector:
    def __init__(self, model_path='../../models/'):
        self.model_path = model_path
        
        # Models
        self.isolation_forest = None
        self.random_forest = None
        self.gradient_boost = None
        self.scaler = None
        self.feature_names = []
        
        # Compatibility property for main.py health check
        self._model_loaded = False
        
        # Enhanced thresholds (v2)
        self.thresholds = {
            'volume_spike_multiplier': 4.0,
            'rapid_trade_window': 120,
            'rapid_trade_count': 8,
            'wash_trade_window': 300,
            'unusual_hour_start': 20,
            'unusual_hour_end': 6,
            'extreme_volume_multiplier': 8.0,
            'price_deviation_threshold': 0.05
        }
        
        # Attempt to load models on init
        self.load_models()

    @property
    def model(self):
        """Property to satisfy main.py health_check which checks fraud_detector.model"""
        return self.isolation_forest if self._model_loaded else None

    def load_training_data(self):
        """Load training data from database"""
        print("📊 Loading training data from database...")
        
        query = """
        SELECT 
            t.trade_id, t.user_id, t.stock_id, t.trade_type, t.quantity, t.price,
            t.total_value, t.timestamp, t.is_fraudulent, t.fraud_type,
            u.typical_order_size, u.typical_daily_trades, u.risk_profile,
            s.current_price as stock_price
        FROM trades t
        JOIN users u ON t.user_id = u.user_id
        JOIN stocks s ON t.stock_id = s.stock_id
        ORDER BY t.timestamp
        """
        
        with engine.connect() as conn:
            result = conn.execute(text(query))
            rows = result.fetchall()
            columns = result.keys()
            df = pd.DataFrame(rows, columns=columns)
        
        if len(df) == 0:
            print("❌ No training data found!")
            return pd.DataFrame()
        
        print(f"✅ Loaded {len(df)} trades")
        return df

    def _calculate_aggregates(self, df):
        """Calculate user and stock aggregates for training data"""
        # User Stats
        user_stats = df.groupby('user_id').agg({
            'trade_id': 'count',
            'total_value': ['mean', 'std', 'min', 'max']
        }).reset_index()
        user_stats.columns = ['user_id', 'user_trade_count', 'user_avg_value', 
                              'user_std_value', 'user_min_value', 'user_max_value']
        
        # Stock Stats
        stock_stats = df.groupby('stock_id').agg({
            'trade_id': 'count',
            'total_value': 'mean'
        }).reset_index()
        stock_stats.columns = ['stock_id', 'stock_trade_count', 'stock_avg_value']
        
        # Merge
        df = df.merge(user_stats, on='user_id', how='left')
        df = df.merge(stock_stats, on='stock_id', how='left')
        
        # Fill NA
        df['user_avg_value'] = df['user_avg_value'].fillna(df['typical_order_size'])
        df['user_std_value'] = df['user_std_value'].fillna(0)
        df['user_min_value'] = df['user_min_value'].fillna(0)
        df['user_max_value'] = df['user_max_value'].fillna(0)
        df['stock_trade_count'] = df['stock_trade_count'].fillna(0)
        
        return df

    def engineer_features(self, df):
        """Engineer enhanced features for ML model"""
        # Ensure input has necessary aggregate columns (provided by _calculate_aggregates or _get_db_stats)
        # If missing, fill with defaults (safe for single-row edge cases if DB query failed)
        required_cols = ['user_trade_count', 'user_avg_value', 'user_std_value', 
                         'user_min_value', 'user_max_value', 'stock_trade_count']
        for col in required_cols:
            if col not in df.columns:
                df[col] = 0
        
        # Convert types
        numeric_cols = ['quantity', 'price', 'total_value', 'typical_order_size', 
                       'typical_daily_trades', 'stock_price', 'user_avg_value', 'user_std_value']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].astype(float)
        
        features = pd.DataFrame()
        
        # ========== BASIC FEATURES ==========
        features['quantity'] = df['quantity']
        features['price'] = df['price']
        features['total_value'] = df['total_value']
        features['typical_order_size'] = df['typical_order_size']
        
        # ========== DEVIATION FEATURES ==========
        features['size_deviation'] = (df['total_value'] - df['typical_order_size']) / (df['typical_order_size'] + 1)
        features['size_ratio'] = df['total_value'] / (df['typical_order_size'] + 1)
        features['log_size_ratio'] = np.log1p(features['size_ratio'])
        features['extreme_deviation'] = (features['size_ratio'] > self.thresholds['extreme_volume_multiplier']).astype(int)
        
        # ========== TIME FEATURES ==========
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
             df['timestamp'] = pd.to_datetime(df['timestamp'])
             
        features['hour'] = df['timestamp'].dt.hour
        features['day_of_week'] = df['timestamp'].dt.dayofweek
        features['is_weekend'] = (df['timestamp'].dt.dayofweek >= 5).astype(int)
        features['is_monday'] = (df['timestamp'].dt.dayofweek == 0).astype(int)
        features['is_friday'] = (df['timestamp'].dt.dayofweek == 4).astype(int)
        
        # Time of day
        features['is_morning'] = ((features['hour'] >= 6) & (features['hour'] < 12)).astype(int)
        features['is_afternoon'] = ((features['hour'] >= 12) & (features['hour'] < 17)).astype(int)
        features['is_evening'] = ((features['hour'] >= 17) & (features['hour'] < 22)).astype(int)
        features['is_night'] = ((features['hour'] >= 22) | (features['hour'] < 6)).astype(int)
        
        features['unusual_hour'] = ((features['hour'] < 6) | (features['hour'] >= 20)).astype(int)
        features['outside_trading_hours'] = ((features['hour'] < 9) | (features['hour'] >= 16)).astype(int)
        features['extreme_unusual_hour'] = ((features['hour'] < 4) | (features['hour'] >= 22)).astype(int)
        
        # ========== TRADE TYPE ==========
        features['is_buy'] = (df['trade_type'] == 'BUY').astype(int)
        
        # ========== RISK PROFILE ==========
        risk_map = {'low': 0, 'medium': 1, 'high': 2}
        features['risk_profile'] = df['risk_profile'].map(risk_map).fillna(1)
        features['is_high_risk_user'] = (df['risk_profile'] == 'high').astype(int)
        
        # ========== PRICE FEATURES ==========
        features['price_deviation'] = np.abs(df['price'] - df['stock_price']) / (df['stock_price'] + 1)
        features['price_above_market'] = (df['price'] > df['stock_price']).astype(int)
        features['extreme_price_deviation'] = (features['price_deviation'] > self.thresholds['price_deviation_threshold']).astype(int)
        
        # ========== USER AGGREGATION FEATURES ==========
        features['user_trade_count'] = df['user_trade_count']
        features['user_avg_value'] = df['user_avg_value']
        features['user_std_value'] = df['user_std_value']
        
        # Z-score
        features['value_zscore'] = (df['total_value'] - features['user_avg_value']) / (features['user_std_value'] + 1e-6)
        features['extreme_zscore'] = (np.abs(features['value_zscore']) > 3).astype(int)
        
        # Coefficient of variation
        features['user_cv'] = features['user_std_value'] / (features['user_avg_value'] + 1)
        
        # Range features
        features['value_range_ratio'] = (df['user_max_value'] - df['user_min_value']) / (features['user_avg_value'] + 1)
        
        # ========== STOCK FEATURES ==========
        features['stock_popularity'] = df['stock_trade_count']
        # Use a hardcoded median approximation if we don't have the full population, 
        # or rely on the loaded model's expectation if scaled. 
        # Here we just use a threshold of 10 for "popular" if single inference.
        features['is_popular_stock'] = (features['stock_popularity'] > 10).astype(int) 
        
        # ========== INTERACTION FEATURES ==========
        features['size_time_interaction'] = features['size_ratio'] * features['unusual_hour']
        features['risk_size_interaction'] = features['risk_profile'] * features['size_ratio']
        features['weekend_large_trade'] = features['is_weekend'] * (features['size_ratio'] > 3).astype(int)
        
        self.feature_names = features.columns.tolist()
        return features

    def train_models(self):
        """Train multiple models and create ensemble"""
        print("\n" + "="*60)
        print("🤖 TRAINING ENHANCED FRAUD DETECTION MODELS")
        print("="*60)
        
        # Load and Prepare Data
        df = self.load_training_data()
        if len(df) == 0: return None
        
        df = self._calculate_aggregates(df)
        
        # Engineer features
        X = self.engineer_features(df)
        y = df['is_fraudulent'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        
        # Scale
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train Isolation Forest
        print("\n🌲 Training Isolation Forest...")
        self.isolation_forest = IsolationForest(contamination=0.21, random_state=42, n_estimators=150, n_jobs=-1)
        self.isolation_forest.fit(X_train_scaled)
        
        # Train Random Forest
        print("🌳 Training Random Forest...")
        self.random_forest = RandomForestClassifier(n_estimators=200, max_depth=15, class_weight='balanced', random_state=42, n_jobs=-1)
        self.random_forest.fit(X_train_scaled, y_train)
        
        # Train Gradient Boosting
        print("🚀 Training Gradient Boosting...")
        self.gradient_boost = GradientBoostingClassifier(n_estimators=150, learning_rate=0.1, max_depth=5, random_state=42)
        self.gradient_boost.fit(X_train_scaled, y_train)
        
        # Evaluate Ensemble
        print("\n🎯 Evaluating Ensemble...")
        if_scores = self.isolation_forest.score_samples(X_test_scaled)
        rf_probs = self.random_forest.predict_proba(X_test_scaled)[:, 1]
        gb_probs = self.gradient_boost.predict_proba(X_test_scaled)[:, 1]
        
        if_probs = 1 / (1 + np.exp(if_scores)) 
        ensemble_probs = (if_probs * 0.2 + rf_probs * 0.4 + gb_probs * 0.4)
        ensemble_pred = (ensemble_probs > 0.5).astype(int)
        
        acc = accuracy_score(y_test, ensemble_pred)
        print(f"✅ Ensemble Accuracy: {acc:.2%}")
        
        self.save_models()
        self._model_loaded = True
        return {'accuracy': acc}

    def save_models(self):
        """Save all trained models"""
        try:
            os.makedirs(self.model_path, exist_ok=True)
            joblib.dump(self.isolation_forest, os.path.join(self.model_path, 'isolation_forest_v2.pkl'))
            joblib.dump(self.random_forest, os.path.join(self.model_path, 'random_forest_v2.pkl'))
            joblib.dump(self.gradient_boost, os.path.join(self.model_path, 'gradient_boost_v2.pkl'))
            joblib.dump(self.scaler, os.path.join(self.model_path, 'scaler_v2.pkl'))
            joblib.dump(self.feature_names, os.path.join(self.model_path, 'feature_names_v2.pkl'))
            print(f"✅ Models saved to {self.model_path}")
        except Exception as e:
            print(f"❌ Error saving models: {e}")

    def load_models(self):
        """Load trained models"""
        try:
            self.isolation_forest = joblib.load(os.path.join(self.model_path, 'isolation_forest_v2.pkl'))
            self.random_forest = joblib.load(os.path.join(self.model_path, 'random_forest_v2.pkl'))
            self.gradient_boost = joblib.load(os.path.join(self.model_path, 'gradient_boost_v2.pkl'))
            self.scaler = joblib.load(os.path.join(self.model_path, 'scaler_v2.pkl'))
            self.feature_names = joblib.load(os.path.join(self.model_path, 'feature_names_v2.pkl'))
            self._model_loaded = True
            print("✅ Enhanced models loaded successfully")
            return True
        except Exception as e:
            print(f"⚠️ Could not load models: {e}")
            self._model_loaded = False
            return False
            
    # Alias for backward compatibility
    load_model = load_models

    def _get_db_stats(self, user_id, stock_id):
        """Fetch individual real-time stats for inference"""
        stats = {}
        try:
            with engine.connect() as conn:
                # User Stats
                u_query = text("""
                    SELECT count(*), avg(total_value), stddev(total_value), min(total_value), max(total_value)
                    FROM trades WHERE user_id = :uid
                """)
                row = conn.execute(u_query, {"uid": user_id}).fetchone()
                stats['user_trade_count'] = row[0]
                stats['user_avg_value'] = float(row[1]) if row[1] else 0
                stats['user_std_value'] = float(row[2]) if row[2] else 0
                stats['user_min_value'] = float(row[3]) if row[3] else 0
                stats['user_max_value'] = float(row[4]) if row[4] else 0
                
                # Stock Stats
                s_query = text("SELECT count(*), avg(total_value) FROM trades WHERE stock_id = :sid")
                s_row = conn.execute(s_query, {"sid": stock_id}).fetchone()
                stats['stock_trade_count'] = s_row[0]
                stats['stock_avg_value'] = float(s_row[1]) if s_row[1] else 0
        except Exception as e:
            print(f"Error fetching stats: {e}")
            # Fallbacks
            stats = {k: 0 for k in ['user_trade_count', 'user_avg_value', 'user_std_value', 
                                   'user_min_value', 'user_max_value', 'stock_trade_count', 'stock_avg_value']}
        return stats

    def check_rule_based_fraud(self, trade_data, user_recent_trades):
        """Rule-based checks"""
        patterns = {
            'wash_trading': False, 'volume_spike': False, 
            'unusual_timing': False, 'rapid_trading': False
        }
        
        # Volume Spike
        if trade_data.get('typical_order_size', 0) > 0:
            if (trade_data['total_value'] / trade_data['typical_order_size']) > self.thresholds['volume_spike_multiplier']:
                patterns['volume_spike'] = True
        
        # Unusual Timing
        hour = trade_data['hour']
        if hour < self.thresholds['unusual_hour_end'] or hour >= self.thresholds['unusual_hour_start']:
            patterns['unusual_timing'] = True
            
        # Rapid & Wash Trading (requires history)
        if user_recent_trades is not None and not user_recent_trades.empty:
            # Wash
            current_time = pd.to_datetime(trade_data['timestamp'])
            wash_win = current_time - timedelta(seconds=self.thresholds['wash_trade_window'])
            recent = user_recent_trades[pd.to_datetime(user_recent_trades['timestamp']) >= wash_win]
            
            same_stock = recent[recent['stock_id'] == trade_data['stock_id']]
            opposite_type = 'SELL' if trade_data['trade_type'] == 'BUY' else 'BUY'
            if not same_stock.empty and opposite_type in same_stock['trade_type'].values:
                patterns['wash_trading'] = True
                
            # Rapid
            rapid_win = current_time - timedelta(seconds=self.thresholds['rapid_trade_window'])
            recent_rapid = user_recent_trades[pd.to_datetime(user_recent_trades['timestamp']) >= rapid_win]
            if len(recent_rapid) >= self.thresholds['rapid_trade_count']:
                patterns['rapid_trading'] = True
                
        return patterns

    def calculate_risk_score(self, ml_score, rule_patterns):
        # ml_score is 0-1 probability (ensemble output)
        ml_contribution = ml_score * 60
        
        rule_contribution = 0
        if rule_patterns['wash_trading']: rule_contribution += 30
        if rule_patterns['volume_spike']: rule_contribution += 20
        if rule_patterns['rapid_trading']: rule_contribution += 15
        if rule_patterns['unusual_timing']: rule_contribution += 10
        
        return min(100, ml_contribution + rule_contribution)

    def generate_explanation(self, risk_score, patterns, trade_data):
        explanations = []
        if patterns['wash_trading']: explanations.append("Wash trading detected")
        if patterns['volume_spike']: 
            mult = trade_data['total_value'] / (trade_data['typical_order_size'] or 1)
            explanations.append(f"Volume spike ({mult:.1f}x typical)")
        if patterns['rapid_trading']: explanations.append("High frequency trading")
        if patterns['unusual_timing']: explanations.append("Unusual hour")
        
        if not explanations and risk_score > 50:
            explanations.append("ML Model detected suspicious pattern")
            
        if not explanations:
            explanations.append("Normal trade")
            
        return " | ".join(explanations)

    def predict_fraud(self, trade_data, user_recent_trades=None):
        """Real-time prediction"""
        if not self._model_loaded:
            # Try loading again
            if not self.load_models():
                return {'is_fraud': False, 'risk_score': 0, 'ml_score': 0, 'alert_level': 'low', 
                        'detected_patterns': {}, 'explanation': "Models not ready"}

        # 1. Enrich Data
        stats = self._get_db_stats(trade_data['user_id'], trade_data['stock_id'])
        full_data = trade_data.copy()
        full_data.update(stats)
        
        # 2. Prepare DataFrame
        df = pd.DataFrame([full_data])
        
        # 3. Features
        X_df = self.engineer_features(df)
        X_scaled = self.scaler.transform(X_df[self.feature_names])
        
        # 4. Ensemble Prediction
        # Isolation Forest (scores are negative anomaly scores)
        if_score = self.isolation_forest.score_samples(X_scaled)[0]
        if_prob = 1 / (1 + np.exp(if_score))
        
        rf_prob = self.random_forest.predict_proba(X_scaled)[0][1]
        gb_prob = self.gradient_boost.predict_proba(X_scaled)[0][1]
        
        ensemble_prob = (if_prob * 0.2 + rf_prob * 0.4 + gb_prob * 0.4)
        is_fraud_ml = ensemble_prob > 0.5
        
        # 5. Rule Based
        patterns = self.check_rule_based_fraud(full_data, user_recent_trades)
        
        # 6. Score
        risk_score = self.calculate_risk_score(ensemble_prob, patterns)
        
        # Alert Level
        if risk_score >= 80: alert_level = 'critical'
        elif risk_score >= 60: alert_level = 'high'
        elif risk_score >= 40: alert_level = 'medium'
        else: alert_level = 'low'
        
        return {
            'is_fraud': bool(is_fraud_ml or any(patterns.values())),
            'risk_score': round(risk_score, 2),
            'ml_score': round(ensemble_prob, 4),
            'alert_level': alert_level,
            'detected_patterns': patterns,
            'explanation': self.generate_explanation(risk_score, patterns, full_data)
        }

def main():
    detector = FraudDetector()
    detector.train_models()

if __name__ == "__main__":
    main()
