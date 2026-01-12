"""
backend/app/utils/helpers.py
Helper utility functions
"""

from datetime import datetime
from typing import Dict, Any


def format_currency(value: float) -> str:
    """Format a value as currency"""
    return f"${value:,.2f}"


def format_percentage(value: float) -> str:
    """Format a value as percentage"""
    return f"{value:.2f}%"


def get_alert_color(alert_level: str) -> str:
    """Get color code for alert level"""
    colors = {
        'low': '#28a745',      # green
        'medium': '#ffc107',   # yellow
        'high': '#fd7e14',     # orange
        'critical': '#dc3545'  # red
    }
    return colors.get(alert_level, '#6c757d')


def calculate_risk_category(risk_score: float) -> str:
    """Calculate risk category from score"""
    if risk_score >= 80:
        return 'critical'
    elif risk_score >= 60:
        return 'high'
    elif risk_score >= 40:
        return 'medium'
    else:
        return 'low'


def format_timestamp(dt: datetime) -> str:
    """Format datetime for display"""
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def parse_detected_patterns(patterns: Dict[str, bool]) -> list:
    """Parse detected patterns into readable list"""
    pattern_names = {
        'wash_trading': 'Wash Trading',
        'volume_spike': 'Volume Spike',
        'unusual_timing': 'Unusual Timing',
        'rapid_trading': 'Rapid Trading'
    }
    
    detected = []
    for key, value in patterns.items():
        if value:
            detected.append(pattern_names.get(key, key))
    
    return detected if detected else ['None']


def sanitize_input(text: str) -> str:
    """Sanitize user input"""
    if not text:
        return ""
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', '"', "'", ';', '--', '/*', '*/']
    result = text
    for char in dangerous_chars:
        result = result.replace(char, '')
    return result.strip()


def validate_trade_params(quantity: int, price: float) -> Dict[str, Any]:
    """Validate trade parameters"""
    errors = []
    
    if quantity <= 0:
        errors.append("Quantity must be positive")
    
    if quantity > 1000000:
        errors.append("Quantity exceeds maximum limit")
    
    if price <= 0:
        errors.append("Price must be positive")
    
    if price > 100000:
        errors.append("Price exceeds maximum limit")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }
