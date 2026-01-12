"""
backend/app/services/notification_service.py
Notification service for alerting on fraud detection
"""

import os
from datetime import datetime
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()


class NotificationService:
    """Service for sending notifications on fraud alerts"""
    
    def __init__(self):
        self.email_enabled = os.getenv("EMAIL_ENABLED", "false").lower() == "true"
        self.sms_enabled = os.getenv("SMS_ENABLED", "false").lower() == "true"
        self.webhook_url = os.getenv("WEBHOOK_URL")
        
    async def send_fraud_alert(
        self,
        alert_data: Dict[str, Any],
        recipients: Optional[list] = None
    ) -> Dict[str, bool]:
        """Send fraud alert through configured channels"""
        results = {
            'email': False,
            'sms': False,
            'webhook': False,
            'log': True
        }
        
        # Always log the alert
        self._log_alert(alert_data)
        
        # Send email notification
        if self.email_enabled and recipients:
            results['email'] = await self._send_email(alert_data, recipients)
        
        # Send SMS notification for critical alerts
        if self.sms_enabled and alert_data.get('alert_level') == 'critical':
            results['sms'] = await self._send_sms(alert_data)
        
        # Send webhook notification
        if self.webhook_url:
            results['webhook'] = await self._send_webhook(alert_data)
        
        return results
    
    def _log_alert(self, alert_data: Dict[str, Any]) -> None:
        """Log alert to file"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'alert_level': alert_data.get('alert_level'),
            'risk_score': alert_data.get('risk_score'),
            'trade_id': alert_data.get('trade_id'),
            'user_id': alert_data.get('user_id'),
            'detected_patterns': alert_data.get('detected_patterns')
        }
        
        # Log to console
        print(f"🚨 FRAUD ALERT: {log_entry}")
        
        # Could also write to file
        # with open('logs/alerts.log', 'a') as f:
        #     f.write(json.dumps(log_entry) + '\n')
    
    async def _send_email(
        self,
        alert_data: Dict[str, Any],
        recipients: list
    ) -> bool:
        """Send email notification"""
        try:
            # Placeholder for email sending logic
            # In production, integrate with SendGrid, SES, etc.
            print(f"📧 Email sent to {recipients}")
            return True
        except Exception as e:
            print(f"❌ Email failed: {e}")
            return False
    
    async def _send_sms(self, alert_data: Dict[str, Any]) -> bool:
        """Send SMS notification"""
        try:
            # Placeholder for SMS sending logic
            # In production, integrate with Twilio, etc.
            print(f"📱 SMS sent for critical alert")
            return True
        except Exception as e:
            print(f"❌ SMS failed: {e}")
            return False
    
    async def _send_webhook(self, alert_data: Dict[str, Any]) -> bool:
        """Send webhook notification"""
        try:
            # Placeholder for webhook logic
            # In production, use httpx or aiohttp to POST
            print(f"🔗 Webhook sent to {self.webhook_url}")
            return True
        except Exception as e:
            print(f"❌ Webhook failed: {e}")
            return False
    
    def format_alert_message(self, alert_data: Dict[str, Any]) -> str:
        """Format alert data into readable message"""
        message = f"""
🚨 FRAUD ALERT - {alert_data.get('alert_level', 'unknown').upper()}

Trade ID: {alert_data.get('trade_id')}
User: {alert_data.get('username')} (ID: {alert_data.get('user_id')})
Stock: {alert_data.get('stock_symbol')}
Trade Type: {alert_data.get('trade_type')}
Amount: ${alert_data.get('total_value', 0):,.2f}

Risk Score: {alert_data.get('risk_score', 0):.1f}/100
Detected Patterns: {', '.join(k for k, v in alert_data.get('detected_patterns', {}).items() if v)}

Time: {alert_data.get('timestamp', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
        """
        return message.strip()


# Singleton instance
notification_service = NotificationService()
