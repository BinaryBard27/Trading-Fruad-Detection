"""
backend/tests/test_websocket.py
Unit Tests for WebSocket Manager
"""

import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestWebSocketManager:
    """Test WebSocket connection manager"""
    
    @pytest.fixture
    def manager(self):
        from app.websocket_manager import ConnectionManager
        return ConnectionManager()
    
    @pytest.fixture
    def mock_websocket(self):
        ws = AsyncMock()
        ws.accept = AsyncMock()
        ws.send_json = AsyncMock()
        ws.receive_json = AsyncMock(return_value={'type': 'ping'})
        ws.close = AsyncMock()
        return ws
    
    def test_manager_initialization(self, manager):
        assert manager.active_connections == []
        assert 'alerts' in manager.rooms
        assert 'dashboard' in manager.rooms
        assert manager.stats['total_connections'] == 0
    
    @pytest.mark.asyncio
    async def test_connect(self, manager, mock_websocket):
        result = await manager.connect(mock_websocket, user_id=1, rooms=['alerts'])
        
        assert result == True
        assert mock_websocket in manager.active_connections
        assert mock_websocket in manager.rooms['alerts']
        assert manager.stats['total_connections'] == 1
    
    def test_disconnect(self, manager, mock_websocket):
        manager.active_connections.append(mock_websocket)
        manager.rooms['alerts'].add(mock_websocket)
        manager.connection_info[mock_websocket] = {'user_id': 1}
        
        manager.disconnect(mock_websocket)
        
        assert mock_websocket not in manager.active_connections
        assert mock_websocket not in manager.rooms['alerts']
    
    @pytest.mark.asyncio
    async def test_send_personal_message(self, manager, mock_websocket):
        manager.active_connections.append(mock_websocket)
        
        await manager.send_personal_message({'type': 'test'}, mock_websocket)
        
        mock_websocket.send_json.assert_called_with({'type': 'test'})
        assert manager.stats['messages_sent'] == 1
    
    @pytest.mark.asyncio
    async def test_broadcast_to_room(self, manager, mock_websocket):
        manager.rooms['alerts'].add(mock_websocket)
        
        await manager.broadcast({'type': 'alert'}, room='alerts')
        
        mock_websocket.send_json.assert_called()
    
    @pytest.mark.asyncio
    async def test_broadcast_alert(self, manager, mock_websocket):
        manager.rooms['alerts'].add(mock_websocket)
        
        alert = {'alert_id': 1, 'alert_level': 'high'}
        await manager.broadcast_alert(alert)
        
        assert manager.stats['alerts_broadcast'] == 1
    
    def test_join_room(self, manager, mock_websocket):
        manager.connection_info[mock_websocket] = {'rooms': []}
        
        manager.join_room(mock_websocket, 'admin')
        
        assert mock_websocket in manager.rooms['admin']
    
    def test_leave_room(self, manager, mock_websocket):
        manager.rooms['alerts'].add(mock_websocket)
        manager.connection_info[mock_websocket] = {'rooms': ['alerts']}
        
        manager.leave_room(mock_websocket, 'alerts')
        
        assert mock_websocket not in manager.rooms['alerts']
    
    def test_get_connection_count(self, manager, mock_websocket):
        manager.active_connections.append(mock_websocket)
        
        assert manager.get_connection_count() == 1
    
    def test_get_stats(self, manager):
        stats = manager.get_stats()
        
        assert 'active_connections' in stats
        assert 'rooms' in stats
        assert 'messages_sent' in stats
