"""
backend/app/websocket_manager.py
WebSocket Manager for Real-time Alert Streaming
"""

import asyncio
import json
from typing import Dict, List, Set, Optional
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        # All active connections
        self.active_connections: List[WebSocket] = []
        
        # Connections by room/channel
        self.rooms: Dict[str, Set[WebSocket]] = {
            'alerts': set(),      # Real-time alerts
            'dashboard': set(),   # Dashboard updates
            'trades': set(),      # Trade notifications
            'admin': set(),       # Admin-only notifications
        }
        
        # User-specific connections
        self.user_connections: Dict[int, Set[WebSocket]] = {}
        
        # Connection metadata
        self.connection_info: Dict[WebSocket, Dict] = {}
        
        # Stats
        self.stats = {
            'total_connections': 0,
            'messages_sent': 0,
            'alerts_broadcast': 0,
        }
    
    async def connect(self, websocket: WebSocket, user_id: int = None, 
                      rooms: List[str] = None) -> bool:
        """Accept a new WebSocket connection"""
        try:
            await websocket.accept()
            
            # Add to active connections
            self.active_connections.append(websocket)
            self.stats['total_connections'] += 1
            
            # Store connection metadata
            self.connection_info[websocket] = {
                'user_id': user_id,
                'connected_at': datetime.now().isoformat(),
                'rooms': rooms or ['alerts'],
            }
            
            # Add to specified rooms
            if rooms:
                for room in rooms:
                    if room in self.rooms:
                        self.rooms[room].add(websocket)
            else:
                # Default to alerts room
                self.rooms['alerts'].add(websocket)
            
            # Add to user-specific connections
            if user_id:
                if user_id not in self.user_connections:
                    self.user_connections[user_id] = set()
                self.user_connections[user_id].add(websocket)
            
            logger.info(f"🔌 WebSocket connected: user={user_id}, rooms={rooms}")
            
            # Send welcome message
            await self.send_personal_message({
                'type': 'connection_established',
                'message': 'Connected to Trading Fraud Detection real-time stream',
                'timestamp': datetime.now().isoformat(),
                'rooms': rooms or ['alerts']
            }, websocket)
            
            return True
            
        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            return False
    
    def disconnect(self, websocket: WebSocket):
        """Handle WebSocket disconnection"""
        try:
            # Remove from active connections
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
            
            # Remove from rooms
            for room in self.rooms.values():
                room.discard(websocket)
            
            # Remove from user connections
            info = self.connection_info.get(websocket)
            if info and info.get('user_id'):
                user_id = info['user_id']
                if user_id in self.user_connections:
                    self.user_connections[user_id].discard(websocket)
                    if not self.user_connections[user_id]:
                        del self.user_connections[user_id]
            
            # Remove metadata
            if websocket in self.connection_info:
                del self.connection_info[websocket]
            
            logger.info("🔌 WebSocket disconnected")
            
        except Exception as e:
            logger.error(f"WebSocket disconnect error: {e}")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to a specific connection"""
        try:
            await websocket.send_json(message)
            self.stats['messages_sent'] += 1
        except Exception as e:
            logger.warning(f"Failed to send personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: dict, room: str = None):
        """Broadcast message to all connections or a specific room"""
        connections = self.rooms.get(room, set()) if room else self.active_connections
        
        disconnected = []
        
        for connection in connections:
            try:
                await connection.send_json(message)
                self.stats['messages_sent'] += 1
            except Exception as e:
                logger.warning(f"Broadcast error: {e}")
                disconnected.append(connection)
        
        # Cleanup disconnected
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_alert(self, alert: dict):
        """Broadcast a new fraud alert to all subscribed clients"""
        message = {
            'type': 'new_alert',
            'alert': alert,
            'timestamp': datetime.now().isoformat()
        }
        
        await self.broadcast(message, room='alerts')
        self.stats['alerts_broadcast'] += 1
        
        logger.info(f"📢 Alert broadcast: level={alert.get('alert_level')}, "
                   f"clients={len(self.rooms.get('alerts', []))}")
    
    async def broadcast_trade(self, trade: dict, is_fraudulent: bool = False):
        """Broadcast trade notification"""
        message = {
            'type': 'trade_analyzed',
            'trade': trade,
            'is_fraudulent': is_fraudulent,
            'timestamp': datetime.now().isoformat()
        }
        
        await self.broadcast(message, room='trades')
    
    async def broadcast_stats_update(self, stats: dict):
        """Broadcast dashboard stats update"""
        message = {
            'type': 'stats_update',
            'stats': stats,
            'timestamp': datetime.now().isoformat()
        }
        
        await self.broadcast(message, room='dashboard')
    
    async def send_to_user(self, user_id: int, message: dict):
        """Send message to a specific user's connections"""
        if user_id not in self.user_connections:
            return
        
        disconnected = []
        
        for connection in self.user_connections[user_id]:
            try:
                await connection.send_json(message)
                self.stats['messages_sent'] += 1
            except Exception as e:
                logger.warning(f"User message error: {e}")
                disconnected.append(connection)
        
        # Cleanup disconnected
        for connection in disconnected:
            self.disconnect(connection)
    
    async def send_admin_notification(self, message: dict):
        """Send notification to admin connections only"""
        message['type'] = 'admin_notification'
        message['timestamp'] = datetime.now().isoformat()
        
        await self.broadcast(message, room='admin')
    
    def join_room(self, websocket: WebSocket, room: str):
        """Add a connection to a room"""
        if room in self.rooms:
            self.rooms[room].add(websocket)
            
            # Update connection info
            if websocket in self.connection_info:
                rooms = self.connection_info[websocket].get('rooms', [])
                if room not in rooms:
                    rooms.append(room)
    
    def leave_room(self, websocket: WebSocket, room: str):
        """Remove a connection from a room"""
        if room in self.rooms:
            self.rooms[room].discard(websocket)
            
            # Update connection info
            if websocket in self.connection_info:
                rooms = self.connection_info[websocket].get('rooms', [])
                if room in rooms:
                    rooms.remove(room)
    
    def get_connection_count(self, room: str = None) -> int:
        """Get number of active connections"""
        if room:
            return len(self.rooms.get(room, set()))
        return len(self.active_connections)
    
    def get_stats(self) -> dict:
        """Get WebSocket connection statistics"""
        return {
            'active_connections': len(self.active_connections),
            'rooms': {name: len(conns) for name, conns in self.rooms.items()},
            'unique_users': len(self.user_connections),
            'total_connections': self.stats['total_connections'],
            'messages_sent': self.stats['messages_sent'],
            'alerts_broadcast': self.stats['alerts_broadcast'],
        }
    
    async def ping_all(self):
        """Send ping to all connections (keep-alive)"""
        message = {
            'type': 'ping',
            'timestamp': datetime.now().isoformat()
        }
        
        disconnected = []
        
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        
        # Cleanup disconnected
        for connection in disconnected:
            self.disconnect(connection)


# Global WebSocket manager instance
ws_manager = ConnectionManager()


def get_ws_manager() -> ConnectionManager:
    """Get the global WebSocket manager instance"""
    return ws_manager


# Background task for periodic pings
async def websocket_keepalive():
    """Background task to keep WebSocket connections alive"""
    while True:
        await asyncio.sleep(30)  # Ping every 30 seconds
        await ws_manager.ping_all()
