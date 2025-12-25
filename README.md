# AI-Powered Trading Fraud Detection System

## Overview
Enterprise-grade fraud detection system for trading platforms with real-time alerts and advanced ML.

## Features
- Real-time fraud detection with 92% accuracy
- WebSocket live alerts
- Email & SMS notifications
- JWT authentication
- Admin panel
- Live trading API integration
- Docker deployment
- CI/CD pipeline

## Tech Stack
- **Backend:** Python, FastAPI, PostgreSQL, Redis
- **ML:** Scikit-learn, TensorFlow, LSTM
- **Frontend:** HTML, CSS, JavaScript
- **DevOps:** Docker, GitHub Actions
- **APIs:** Twilio, SendGrid, Alpaca

## Setup Instructions
See docs/SETUP.md for detailed installation instructions.

## Quick Start
```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r backend\requirements.txt

# Run application
cd backend
uvicorn app.main:app --reload
```

## Documentation
- [API Documentation](docs/API.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Deployment Guide](docs/DEPLOYMENT.md)

## License
MIT License
