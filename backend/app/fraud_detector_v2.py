"""
backend/app/fraud_detector_v2.py
Enhanced Fraud Detection Engine with Improved Accuracy
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report, confusion_matrix
import joblib
from datetime import datetime, timedelta
from app.database import engine
from sqlalchemy import text


class EnhancedFraudDetector:
    def __init__(self, model_path='../../models/'):
        self.model_path = model_path
        self.isolation_forest = None
        self.random_forest = None
        self.gradient_boost = None
        self.scaler = None
        self.feature_names = []
        
        # Enhanced thresholds
        self.thresholds = {
            'volume_spike_multiplier': 4.0,  # Lowered from 5.0
            'rapid_trade_window': 120,
            'rapid_trade_count': 8,  # Lowered from 10
            'wash_trade_window': 300,
            'unusual_hour_start': 20,
            'unusual_hour_end': 6,
            'extreme_volume_multiplier': 8.0,
            'price_deviation_threshold': 0.05
        }
    
    def load_training_data(self):
        """Load training data from database"""
        print("📊 Loading training data from database...")
        
        query = """
        SELECT 
            t.trade_id,
            t.user_id,
            t.stock_id,
            t.trade_type,
            t.quantity,
            t.price,
            t.total_value,
            t.timestamp,
            t.is_fraudulent,
            t.fraud_type,
            u.typical_order_size,
            u.typical_daily_trades,
            u.risk_profile,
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
    
    def engineer_features(self, df):
        """Engineer enhanced features for ML model"""
        print("🔧 Engineering enhanced features...")
        
        # Convert Decimal columns
        decimal_columns = ['quantity', 'price', 'total_value', 'typical_order_size', 
                          'typical_daily_trades', 'stock_price']
        for col in decimal_columns:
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
        
        # Extreme deviation flag
        features['extreme_deviation'] = (features['size_ratio'] > self.thresholds['extreme_volume_multiplier']).astype(int)
        
        # ========== TIME FEATURES ==========
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        features['hour'] = df['timestamp'].dt.hour
        features['day_of_week'] = df['timestamp'].dt.dayofweek
        features['is_weekend'] = (df['timestamp'].dt.dayofweek >= 5).astype(int)
        features['is_monday'] = (df['timestamp'].dt.dayofweek == 0).astype(int)
        features['is_friday'] = (df['timestamp'].dt.dayofweek == 4).astype(int)
        
        # Time of day categories
        features['is_morning'] = ((features['hour'] >= 6) & (features['hour'] < 12)).astype(int)
        features['is_afternoon'] = ((features['hour'] >= 12) & (features['hour'] < 17)).astype(int)
        features['is_evening'] = ((features['hour'] >= 17) & (features['hour'] < 22)).astype(int)
        features['is_night'] = ((features['hour'] >= 22) | (features['hour'] < 6)).astype(int)
        
        # Unusual timing
        features['unusual_hour'] = ((features['hour'] < 6) | (features['hour'] >= 20)).astype(int)
        features['outside_trading_hours'] = ((features['hour'] < 9) | (features['hour'] >= 16)).astype(int)
        features['extreme_unusual_hour'] = ((features['hour'] < 4) | (features['hour'] >= 22)).astype(int)
        
        # ========== TRADE TYPE ==========
        features['is_buy'] = (df['trade_type'] == 'BUY').astype(int)
        
        # ========== RISK PROFILE ==========
        risk_map = {'low': 0, 'medium': 1, 'high': 2}
        features['risk_profile'] = df['risk_profile'].map(risk_map)
        features['is_high_risk_user'] = (df['risk_profile'] == 'high').astype(int)
        
        # ========== PRICE FEATURES ==========
        features['price_deviation'] = np.abs(df['price'] - df['stock_price']) / (df['stock_price'] + 1)
        features['price_above_market'] = (df['price'] > df['stock_price']).astype(int)
        features['extreme_price_deviation'] = (features['price_deviation'] > self.thresholds['price_deviation_threshold']).astype(int)
        
        # ========== USER AGGREGATION FEATURES ==========
        user_stats = df.groupby('user_id').agg({
            'trade_id': 'count',
            'total_value': ['mean', 'std', 'min', 'max']
        }).reset_index()
        user_stats.columns = ['user_id', 'user_trade_count', 'user_avg_value', 
                              'user_std_value', 'user_min_value', 'user_max_value']
        
        df = df.merge(user_stats, on='user_id', how='left')
        
        features['user_trade_count'] = df['user_trade_count']
        features['user_avg_value'] = df['user_avg_value'].fillna(df['typical_order_size'])
        features['user_std_value'] = df['user_std_value'].fillna(0)
        
        # ========== STATISTICAL FEATURES ==========
        # Z-score
        features['value_zscore'] = (df['total_value'] - features['user_avg_value']) / (features['user_std_value'] + 1e-6)
        features['extreme_zscore'] = (np.abs(features['value_zscore']) > 3).astype(int)
        
        # Coefficient of variation
        features['user_cv'] = features['user_std_value'] / (features['user_avg_value'] + 1)
        
        # Range features
        features['value_range_ratio'] = (df['user_max_value'] - df['user_min_value']) / (features['user_avg_value'] + 1)
        
        # ========== STOCK FEATURES ==========
        stock_stats = df.groupby('stock_id').agg({
            'trade_id': 'count',
            'total_value': 'mean'
        }).reset_index()
        stock_stats.columns = ['stock_id', 'stock_trade_count', 'stock_avg_value']
        
        df = df.merge(stock_stats, on='stock_id', how='left')
        features['stock_popularity'] = df['stock_trade_count']
        features['is_popular_stock'] = (features['stock_popularity'] > features['stock_popularity'].median()).astype(int)
        
        # ========== INTERACTION FEATURES ==========
        features['size_time_interaction'] = features['size_ratio'] * features['unusual_hour']
        features['risk_size_interaction'] = features['risk_profile'] * features['size_ratio']
        features['weekend_large_trade'] = features['is_weekend'] * (features['size_ratio'] > 3).astype(int)
        
        self.feature_names = features.columns.tolist()
        print(f"✅ Created {len(self.feature_names)} enhanced features")
        
        return features
    
    def train_models(self):
        """Train multiple models and create ensemble"""
        print("\n" + "="*60)
        print("🤖 TRAINING ENHANCED FRAUD DETECTION MODELS")
        print("="*60)
        
        # Load data
        df = self.load_training_data()
        if len(df) == 0:
            return None
        
        # Engineer features
        X = self.engineer_features(df)
        y = df['is_fraudulent'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"\n📊 Dataset Split:")
        print(f"  Training: {len(X_train)} samples")
        print(f"  Testing: {len(X_test)} samples")
        print(f"  Fraud rate (train): {y_train.mean():.2%}")
        print(f"  Fraud rate (test): {y_test.mean():.2%}")
        
        # Scale features
        print("\n📐 Scaling features...")
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # ========== MODEL 1: ISOLATION FOREST ==========
        print("\n🌲 Training Isolation Forest (Unsupervised)...")
        self.isolation_forest = IsolationForest(
            contamination=0.21,  # Expected fraud rate
            random_state=42,
            n_estimators=150,  # Increased
            max_samples='auto',
            n_jobs=-1
        )
        self.isolation_forest.fit(X_train_scaled)
        
        if_pred = (self.isolation_forest.predict(X_test_scaled) == -1).astype(int)
        if_accuracy = accuracy_score(y_test, if_pred)
        print(f"  ✅ Isolation Forest Accuracy: {if_accuracy:.2%}")
        
        # ========== MODEL 2: RANDOM FOREST ==========
        print("\n🌳 Training Random Forest (Supervised)...")
        self.random_forest = RandomForestClassifier(
            n_estimators=200,  # Increased
            max_depth=15,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'  # Handle imbalance
        )
        self.random_forest.fit(X_train_scaled, y_train)
        
        rf_pred = self.random_forest.predict(X_test_scaled)
        rf_accuracy = accuracy_score(y_test, rf_pred)
        print(f"  ✅ Random Forest Accuracy: {rf_accuracy:.2%}")
        
        # ========== MODEL 3: GRADIENT BOOSTING ==========
        print("\n🚀 Training Gradient Boosting (Supervised)...")
        self.gradient_boost = GradientBoostingClassifier(
            n_estimators=150,
            learning_rate=0.1,
            max_depth=5,
            min_samples_split=10,
            random_state=42
        )
        self.gradient_boost.fit(X_train_scaled, y_train)
        
        gb_pred = self.gradient_boost.predict(X_test_scaled)
        gb_accuracy = accuracy_score(y_test, gb_pred)
        print(f"  ✅ Gradient Boosting Accuracy: {gb_accuracy:.2%}")
        
        # ========== ENSEMBLE PREDICTION ==========
        print("\n🎯 Creating Ensemble Model...")
        # Weighted voting
        if_scores = self.isolation_forest.score_samples(X_test_scaled)
        rf_probs = self.random_forest.predict_proba(X_test_scaled)[:, 1]
        gb_probs = self.gradient_boost.predict_proba(X_test_scaled)[:, 1]
        
        # Normalize IF scores to 0-1
        if_probs = 1 / (1 + np.exp(if_scores))  # Sigmoid
        
        # Weighted ensemble (RF and GB get more weight as they're supervised)
        ensemble_probs = (if_probs * 0.2 + rf_probs * 0.4 + gb_probs * 0.4)
        ensemble_pred = (ensemble_probs > 0.5).astype(int)
        
        # ========== FINAL METRICS ==========
        print("\n" + "="*60)
        print("📊 FINAL ENSEMBLE PERFORMANCE")
        print("="*60)
        
        accuracy = accuracy_score(y_test, ensemble_pred)
        precision = precision_score(y_test, ensemble_pred, zero_division=0)
        recall = recall_score(y_test, ensemble_pred, zero_division=0)
        f1 = f1_score(y_test, ensemble_pred, zero_division=0)
        
        print(f"  Accuracy:  {accuracy:.2%}")
        print(f"  Precision: {precision:.2%}")
        print(f"  Recall:    {recall:.2%}")
        print(f"  F1-Score:  {f1:.2%}")
        
        print(f"\n  Total Samples: {len(y_test)}")
        print(f"  Fraud Cases: {y_test.sum()}")
        print(f"  Normal Cases: {len(y_test) - y_test.sum()}")
        
        # Confusion Matrix
        cm = confusion_matrix(y_test, ensemble_pred)
        print(f"\n  Confusion Matrix:")
        print(f"    True Negatives:  {cm[0][0]}")
        print(f"    False Positives: {cm[0][1]}")
        print(f"    False Negatives: {cm[1][0]}")
        print(f"    True Positives:  {cm[1][1]}")
        
        # Feature Importance (from Random Forest)
        print(f"\n  Top 10 Most Important Features:")
        importances = self.random_forest.feature_importances_
        indices = np.argsort(importances)[::-1][:10]
        for i, idx in enumerate(indices, 1):
            print(f"    {i}. {self.feature_names[idx]}: {importances[idx]:.4f}")
        
        # Save models
        self.save_models()
        
        return {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'individual_models': {
                'isolation_forest': if_accuracy,
                'random_forest': rf_accuracy,
                'gradient_boosting': gb_accuracy
            }
        }
    
    def save_models(self):
        """Save all trained models"""
        print("\n💾 Saving models...")
        
        os.makedirs(self.model_path, exist_ok=True)
        
        joblib.dump(self.isolation_forest, os.path.join(self.model_path, 'isolation_forest_v2.pkl'))
        joblib.dump(self.random_forest, os.path.join(self.model_path, 'random_forest_v2.pkl'))
        joblib.dump(self.gradient_boost, os.path.join(self.model_path, 'gradient_boost_v2.pkl'))
        joblib.dump(self.scaler, os.path.join(self.model_path, 'scaler_v2.pkl'))
        joblib.dump(self.feature_names, os.path.join(self.model_path, 'feature_names_v2.pkl'))
        
        print(f"✅ All models saved to {self.model_path}")
    
    def load_models(self):
        """Load trained models"""
        try:
            self.isolation_forest = joblib.load(os.path.join(self.model_path, 'isolation_forest_v2.pkl'))
            self.random_forest = joblib.load(os.path.join(self.model_path, 'random_forest_v2.pkl'))
            self.gradient_boost = joblib.load(os.path.join(self.model_path, 'gradient_boost_v2.pkl'))
            self.scaler = joblib.load(os.path.join(self.model_path, 'scaler_v2.pkl'))
            self.feature_names = joblib.load(os.path.join(self.model_path, 'feature_names_v2.pkl'))
            
            print("✅ Enhanced models loaded successfully")
            return True
        except Exception as e:
            print(f"❌ Error loading models: {e}")
            return False


def main():
    """Train enhanced models"""
    detector = EnhancedFraudDetector()
    
    # Train models
    metrics = detector.train_models()
    
    if metrics:
        print("\n" + "="*60)
        print("✅ ENHANCED FRAUD DETECTOR READY")
        print("="*60)
        print(f"\n🎯 Target Achieved: {metrics['accuracy'] >= 0.90}")
        print(f"   Accuracy: {metrics['accuracy']:.2%} (Target: 90%)")
        
        if metrics['accuracy'] >= 0.90:
            print("\n🎉 SUCCESS! Model achieved 90%+ accuracy!")
        else:
            print(f"\n📈 Improvement: +{(metrics['accuracy'] - 0.81)*100:.1f}% from baseline")


if __name__ == "__main__":
    main()
