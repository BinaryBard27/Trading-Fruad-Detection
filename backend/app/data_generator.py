
"""
backend/app/data_generator.py
Generate synthetic trading data with fraud patterns
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from app.database import engine
from sqlalchemy import text

# Set random seed
np.random.seed(42)
random.seed(42)


class TradingDataGenerator:
    def __init__(self):
        self.users = []
        self.stocks = []
        self.trades = []
        
    def generate_users(self, n_users=100):
        """Generate user profiles"""
        print(f"\n📊 Generating {n_users} users...")
        
        risk_profiles = ['low', 'medium', 'high']
        risk_weights = [0.5, 0.35, 0.15]
        
        users = []
        for i in range(n_users):
            risk_profile = random.choices(risk_profiles, weights=risk_weights)[0]
            
            if risk_profile == 'low':
                typical_size = np.random.uniform(1000, 10000)
                daily_trades = np.random.randint(2, 8)
            elif risk_profile == 'medium':
                typical_size = np.random.uniform(10000, 50000)
                daily_trades = np.random.randint(5, 15)
            else:
                typical_size = np.random.uniform(50000, 200000)
                daily_trades = np.random.randint(10, 30)
            
            user = {
                'username': f'trader_{i+1:04d}',
                'email': f'trader{i+1}@trading.com',
                'typical_order_size': round(typical_size, 2),
                'typical_daily_trades': daily_trades,
                'risk_profile': risk_profile,
                'is_active': True
            }
            users.append(user)
        
        self.users = pd.DataFrame(users)
        print(f"✅ Generated {len(self.users)} users")
        return self.users
    
    def get_stocks(self):
        """Get stocks from database"""
        print("\n📈 Loading stocks from database...")
        with engine.connect() as conn:
            result = conn.execute(text("SELECT * FROM stocks"))
            self.stocks = pd.DataFrame(result.fetchall(), columns=result.keys())
        print(f"✅ Loaded {len(self.stocks)} stocks")
        return self.stocks
    
    def generate_normal_trades(self, n_trades=800, days=30):
        """Generate normal trading patterns"""
        print(f"\n💼 Generating {n_trades} normal trades...")
        
        trades = []
        start_date = datetime.now() - timedelta(days=days)
        
        for _ in range(n_trades):
            user = self.users.sample(1).iloc[0]
            stock = self.stocks.sample(1).iloc[0]
            
            # Trading hours: 9:30 AM - 4:00 PM ET
            trade_date = start_date + timedelta(
                days=random.randint(0, days),
                hours=random.randint(9, 16),
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59)
            )
            
            # Skip weekends
            if trade_date.weekday() >= 5:
                continue
            
            # Normal order size with variance
            order_multiplier = np.random.lognormal(0, 0.3)
            order_size = user['typical_order_size'] * order_multiplier
            
            quantity = max(1, int(order_size / float(stock['current_price'])))
            price = float(stock['current_price']) * np.random.uniform(0.98, 1.02)
            
            trade = {
                'user_id': user.name + 1,
                'stock_id': stock['stock_id'],
                'trade_type': random.choice(['BUY', 'SELL']),
                'quantity': quantity,
                'price': round(price, 2),
                'timestamp': trade_date,
                'is_fraudulent': False,
                'fraud_type': None
            }
            trades.append(trade)
        
        print(f"✅ Generated {len(trades)} normal trades")
        return trades
    
    def generate_wash_trading(self, n_frauds=50):
        """Generate wash trading (buy and sell same stock quickly)"""
        print(f"\n🚨 Generating {n_frauds} wash trading patterns...")
        
        trades = []
        start_date = datetime.now() - timedelta(days=30)
        
        for _ in range(n_frauds):
            user = self.users.sample(1).iloc[0]
            stock = self.stocks.sample(1).iloc[0]
            
            base_time = start_date + timedelta(
                days=random.randint(0, 30),
                hours=random.randint(10, 15),
                minutes=random.randint(0, 50)
            )
            
            if base_time.weekday() >= 5:
                continue
            
            quantity = random.randint(50, 500)
            price = float(stock['current_price']) * np.random.uniform(0.98, 1.02)
            
            # BUY
            buy_trade = {
                'user_id': user.name + 1,
                'stock_id': stock['stock_id'],
                'trade_type': 'BUY',
                'quantity': quantity,
                'price': round(price, 2),
                'timestamp': base_time,
                'is_fraudulent': True,
                'fraud_type': 'wash_trading'
            }
            trades.append(buy_trade)
            
            # SELL within 5 minutes
            sell_time = base_time + timedelta(minutes=random.randint(1, 5))
            sell_trade = {
                'user_id': user.name + 1,
                'stock_id': stock['stock_id'],
                'trade_type': 'SELL',
                'quantity': quantity,
                'price': round(price * np.random.uniform(0.99, 1.01), 2),
                'timestamp': sell_time,
                'is_fraudulent': True,
                'fraud_type': 'wash_trading'
            }
            trades.append(sell_trade)
        
        print(f"✅ Generated {len(trades)} wash trading patterns")
        return trades
    
    def generate_volume_spikes(self, n_frauds=40):
        """Generate unusual volume spikes"""
        print(f"\n📊 Generating {n_frauds} volume spike patterns...")
        
        trades = []
        start_date = datetime.now() - timedelta(days=30)
        
        for _ in range(n_frauds):
            user = self.users.sample(1).iloc[0]
            stock = self.stocks.sample(1).iloc[0]
            
            trade_date = start_date + timedelta(
                days=random.randint(0, 30),
                hours=random.randint(9, 16),
                minutes=random.randint(0, 59)
            )
            
            if trade_date.weekday() >= 5:
                continue
            
            # 5-10x normal size
            order_multiplier = np.random.uniform(5, 10)
            order_size = user['typical_order_size'] * order_multiplier
            
            quantity = max(1, int(order_size / float(stock['current_price'])))
            price = float(stock['current_price']) * np.random.uniform(0.98, 1.02)
            
            trade = {
                'user_id': user.name + 1,
                'stock_id': stock['stock_id'],
                'trade_type': random.choice(['BUY', 'SELL']),
                'quantity': quantity,
                'price': round(price, 2),
                'timestamp': trade_date,
                'is_fraudulent': True,
                'fraud_type': 'volume_spike'
            }
            trades.append(trade)
        
        print(f"✅ Generated {len(trades)} volume spike patterns")
        return trades
    
    def generate_unusual_timing(self, n_frauds=30):
        """Generate trades at unusual hours"""
        print(f"\n🌙 Generating {n_frauds} unusual timing patterns...")
        
        trades = []
        start_date = datetime.now() - timedelta(days=30)
        
        for _ in range(n_frauds):
            user = self.users.sample(1).iloc[0]
            stock = self.stocks.sample(1).iloc[0]
            
            # Unusual hours: 12am-6am or 8pm-11:59pm
            unusual_hour = random.choice(list(range(0, 6)) + list(range(20, 24)))
            
            trade_date = start_date + timedelta(
                days=random.randint(0, 30),
                hours=unusual_hour,
                minutes=random.randint(0, 59)
            )
            
            order_multiplier = np.random.lognormal(0, 0.3)
            order_size = user['typical_order_size'] * order_multiplier
            
            quantity = max(1, int(order_size / float(stock['current_price'])))
            price = float(stock['current_price']) * np.random.uniform(0.98, 1.02)
            
            trade = {
                'user_id': user.name + 1,
                'stock_id': stock['stock_id'],
                'trade_type': random.choice(['BUY', 'SELL']),
                'quantity': quantity,
                'price': round(price, 2),
                'timestamp': trade_date,
                'is_fraudulent': True,
                'fraud_type': 'unusual_timing'
            }
            trades.append(trade)
        
        print(f"✅ Generated {len(trades)} unusual timing patterns")
        return trades
    
    def generate_rapid_trading(self, n_frauds=30):
        """Generate rapid trading bursts"""
        print(f"\n⚡ Generating {n_frauds} rapid trading patterns...")
        
        trades = []
        start_date = datetime.now() - timedelta(days=30)
        
        # Create bursts of 10 trades
        for _ in range(n_frauds // 10):
            user = self.users.sample(1).iloc[0]
            
            base_time = start_date + timedelta(
                days=random.randint(0, 30),
                hours=random.randint(10, 14),
                minutes=random.randint(0, 50)
            )
            
            if base_time.weekday() >= 5:
                continue
            
            # 10 trades within 2 minutes
            for i in range(10):
                stock = self.stocks.sample(1).iloc[0]
                
                trade_time = base_time + timedelta(seconds=random.randint(0, 120))
                
                order_multiplier = np.random.lognormal(0, 0.2)
                order_size = user['typical_order_size'] * order_multiplier
                
                quantity = max(1, int(order_size / float(stock['current_price'])))
                price = float(stock['current_price']) * np.random.uniform(0.98, 1.02)
                
                trade = {
                    'user_id': user.name + 1,
                    'stock_id': stock['stock_id'],
                    'trade_type': random.choice(['BUY', 'SELL']),
                    'quantity': quantity,
                    'price': round(price, 2),
                    'timestamp': trade_time,
                    'is_fraudulent': True,
                    'fraud_type': 'rapid_trading'
                }
                trades.append(trade)
        
        print(f"✅ Generated {len(trades)} rapid trading patterns")
        return trades
    
    def generate_all_data(self):
        """Generate complete dataset"""
        print("\n" + "="*50)
        print("🚀 STARTING DATA GENERATION")
        print("="*50)
        
        # Generate users and load stocks
        self.generate_users(100)
        self.get_stocks()
        
        # Generate all trades
        all_trades = []
        all_trades.extend(self.generate_normal_trades(800))
        all_trades.extend(self.generate_wash_trading(50))
        all_trades.extend(self.generate_volume_spikes(40))
        all_trades.extend(self.generate_unusual_timing(30))
        all_trades.extend(self.generate_rapid_trading(30))
        
        self.trades = pd.DataFrame(all_trades)
        self.trades = self.trades.sort_values('timestamp').reset_index(drop=True)
        
        print("\n" + "="*50)
        print("📊 DATA GENERATION SUMMARY")
        print("="*50)
        print(f"  Total Users: {len(self.users)}")
        print(f"  Total Stocks: {len(self.stocks)}")
        print(f"  Total Trades: {len(self.trades)}")
        print(f"  Normal Trades: {len(self.trades[~self.trades['is_fraudulent']])}")
        print(f"  Fraudulent Trades: {len(self.trades[self.trades['is_fraudulent']])}")
        print(f"\n  Fraud Breakdown:")
        
        fraud_counts = self.trades[self.trades['is_fraudulent']]['fraud_type'].value_counts()
        for fraud_type, count in fraud_counts.items():
            print(f"    {fraud_type}: {count}")
        
        return self.users, self.stocks, self.trades
    
    def save_to_database(self):
        """Save generated data to PostgreSQL"""
        print("\n" + "="*50)
        print("💾 SAVING TO DATABASE")
        print("="*50)
        
        try:
            # Check if users already exist
            with engine.connect() as conn:
                result = conn.execute(text("SELECT user_id, username FROM users WHERE username LIKE 'trader_%' ORDER BY user_id"))
                existing_users = result.fetchall()
                
                if len(existing_users) > 0:
                    print(f"  ✅ Found {len(existing_users)} existing users")
                    user_mapping = {row[1]: row[0] for row in existing_users}
                else:
                    # Save new users
                    print("  Saving users...")
                    self.users.to_sql('users', engine, if_exists='append', index=False)
                    print("  ✅ Users saved")
                    
                    # Get user mapping
                    result = conn.execute(text("SELECT user_id, username FROM users WHERE username LIKE 'trader_%' ORDER BY user_id"))
                    existing_users = result.fetchall()
                    user_mapping = {row[1]: row[0] for row in existing_users}
            
            # Update trade user_ids with actual database IDs
            print("  Mapping user IDs to database IDs...")
            print(f"  Sample mapping: {list(user_mapping.items())[:3]}")
            
            # Fix the user_id in trades DataFrame
            def map_user_id(pandas_index):
                username = f'trader_{pandas_index:04d}'
                db_id = user_mapping.get(username)
                if db_id is None:
                    print(f"  ⚠️  Warning: No mapping found for {username}")
                return db_id
            
            self.trades['user_id'] = self.trades['user_id'].apply(map_user_id)
            
            # Remove any trades with None user_id
            before_count = len(self.trades)
            self.trades = self.trades[self.trades['user_id'].notna()]
            after_count = len(self.trades)
            
            if before_count != after_count:
                print(f"  ⚠️  Removed {before_count - after_count} trades with invalid user_ids")
            
            # Save trades
            print(f"  Saving {len(self.trades)} trades...")
            self.trades.to_sql('trades', engine, if_exists='append', index=False)
            print("  ✅ Trades saved")
            
            print("\n" + "="*50)
            print("🎉 ALL DATA SAVED SUCCESSFULLY!")
            print("="*50)
            return True
            
        except Exception as e:
            print(f"\n❌ Error saving data: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """Main execution"""
    generator = TradingDataGenerator()
    
    # Generate all data
    generator.generate_all_data()
    
    # Save to database
    generator.save_to_database()
    
    print("\n✅ Data generation complete!")
    print("You can now run the fraud detection system!")


if __name__ == "__main__":
    main()