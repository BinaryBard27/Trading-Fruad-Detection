# TradeSentinel - AI-Powered Fraud Detection v2

**TradeSentinel** is a high-performance, real-time fraud detection system designed for financial trading platforms. It utilizes an ensemble of advanced machine learning models (Isolation Forest, Random Forest, XGBoost) to detect wash trading, pump-and-dump schemes, and other market manipulation tactics with sub-50ms latency.

## 🚀 Key Features

*   **Ensemble ML Engine (V2)**: Combines unsupervised anomaly detection (Isolation Forest) with supervised classifiers (Random Forest, Gradient Boosting) for high-precision fraud detection.
*   **Real-Time Dashboard**: Interactive, "Cloudflare-style" dashboard for monitoring trades, alerts, and system health.
*   **Advanced Analytics**: Visualizes fraud trends, alert distribution, and threat intelligence.
*   **Comprehensive Risk Scoring**: Provides a unified risk score (0-100) and explainable AI insights for every trade.
*   **Secure API**: FastAPI backend with JWT authentication and Redis-based caching.
*   **Demo Mode**: Built-in demo functionality for easy testing and exploration.

## 🛠️ Technology Stack

*   **Backend**: Python, FastAPI, SQLAlchemy, Scikit-learn, Pandas, Redis (optional for caching)
*   **Frontend**: HTML5, Vanilla JavaScript, CSS3 (Modern Light Theme), Three.js (3D Globe)
*   **Database**: PostgreSQL
*   **Machine Learning**: Scikit-Learn, Joblib

## 📦 Setup & Installation

### Prerequisites
*   Python 3.9+
*   PostgreSQL
*   Git

### 1. Clone the Repository
```bash
git clone https://github.com/BinaryBard27/Trading-Fruad-Detection.git
cd Trading-Fruad-Detection
```

### 2. Backend Setup
Navigate to the backend directory and creates a virtual environment:
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

Set up your `.env` file in the `backend/` directory (see `.env.example`).
Then, initialize the database and run the server:
```bash
# Start the backend server
start_backend.bat
```

### 3. Frontend Setup
The frontend is a static web application. You can simply open `frontend/index.html` in your browser.

## 🖥️ Usage

1.  **Launch the Backend**: Ensure the FastAPI server is running (`http://localhost:8000`).
2.  **Open the Dashboard**: Open `frontend/index.html` and click "Get Started" or "Log In".
3.  **Login**: Use the default admin credentials:
    *   **Username**: `admin`
    *   **Password**: `admin123`
    *   *Or click "Enter Demo Mode" for a quick preview.*
4.  **Analyze Trades**: Use the "Analyze Trade" section to test custom trade parameters against the ML model.

## 🛡️ License

This project is licensed under the MIT License - see the LICENSE file for details.
