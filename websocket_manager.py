"""WebSocket Manager for Real-time Updates"""
import asyncio
import json
import logging
from typing import Dict, Set
from datetime import datetime
import uuid
from fastapi import WebSocket, WebSocketDisconnect
from collections import defaultdict

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections and broadcasts"""
    
    def __init__(self):
        # Active connections by client_id
        self.active_connections: Dict[str, WebSocket] = {}
        # Subscriptions by channel
        self.subscriptions: Dict[str, Set[str]] = defaultdict(set)
        # Connection metadata
        self.connection_info: Dict[str, dict] = {}
        
    async def connect(self, websocket: WebSocket, client_id: str = None):
        """Accept new WebSocket connection"""
        if not client_id:
            client_id = str(uuid.uuid4())
            
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.connection_info[client_id] = {
            "connected_at": datetime.now().isoformat(),
            "subscriptions": set()
        }
        
        # Send welcome message
        await self.send_personal_message({
            "type": "connection",
            "status": "connected",
            "client_id": client_id,
            "timestamp": datetime.now().isoformat()
        }, client_id)
        
        logger.info(f"Client {client_id} connected")
        return client_id
        
    def disconnect(self, client_id: str):
        """Remove connection and clean up subscriptions"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            
        # Remove from all subscriptions
        for channel in list(self.subscriptions.keys()):
            self.subscriptions[channel].discard(client_id)
            if not self.subscriptions[channel]:
                del self.subscriptions[channel]
                
        if client_id in self.connection_info:
            del self.connection_info[client_id]
            
        logger.info(f"Client {client_id} disconnected")
        
    async def subscribe(self, client_id: str, channel: str):
        """Subscribe a client to a channel"""
        if client_id in self.active_connections:
            self.subscriptions[channel].add(client_id)
            if client_id in self.connection_info:
                self.connection_info[client_id]["subscriptions"].add(channel)
                
            await self.send_personal_message({
                "type": "subscription",
                "channel": channel,
                "status": "subscribed",
                "timestamp": datetime.now().isoformat()
            }, client_id)
            
            logger.info(f"Client {client_id} subscribed to {channel}")
            
    async def unsubscribe(self, client_id: str, channel: str):
        """Unsubscribe a client from a channel"""
        if channel in self.subscriptions:
            self.subscriptions[channel].discard(client_id)
            if not self.subscriptions[channel]:
                del self.subscriptions[channel]
                
        if client_id in self.connection_info:
            self.connection_info[client_id]["subscriptions"].discard(channel)
            
        await self.send_personal_message({
            "type": "subscription",
            "channel": channel,
            "status": "unsubscribed",
            "timestamp": datetime.now().isoformat()
        }, client_id)
        
        logger.info(f"Client {client_id} unsubscribed from {channel}")
        
    async def send_personal_message(self, message: dict, client_id: str):
        """Send message to specific client"""
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error sending to {client_id}: {e}")
                self.disconnect(client_id)
                
    async def broadcast_to_channel(self, channel: str, message: dict):
        """Broadcast message to all subscribers of a channel"""
        if channel not in self.subscriptions:
            return
            
        message["channel"] = channel
        message["timestamp"] = datetime.now().isoformat()
        
        disconnected_clients = []
        
        for client_id in self.subscriptions[channel]:
            if client_id in self.active_connections:
                try:
                    await self.active_connections[client_id].send_json(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to {client_id}: {e}")
                    disconnected_clients.append(client_id)
                    
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            self.disconnect(client_id)
            
    async def broadcast_to_all(self, message: dict):
        """Broadcast message to all connected clients"""
        message["timestamp"] = datetime.now().isoformat()
        disconnected_clients = []
        
        for client_id, websocket in self.active_connections.items():
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to {client_id}: {e}")
                disconnected_clients.append(client_id)
                
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            self.disconnect(client_id)
            
    def get_connection_stats(self) -> dict:
        """Get statistics about current connections"""
        return {
            "total_connections": len(self.active_connections),
            "total_channels": len(self.subscriptions),
            "connections_by_channel": {
                channel: len(clients) 
                for channel, clients in self.subscriptions.items()
            },
            "connection_details": [
                {
                    "client_id": client_id,
                    "connected_at": info.get("connected_at"),
                    "subscriptions": list(info.get("subscriptions", []))
                }
                for client_id, info in self.connection_info.items()
            ]
        }

# Global connection manager instance
manager = ConnectionManager()

# Event types for different channels
class EventChannels:
    """WebSocket channel definitions"""
    SYSTEM_STATUS = "system_status"
    TASK_UPDATES = "task_updates"
    MODULE_CHANGES = "module_changes"
    QUEUE_STATS = "queue_stats"
    EXECUTION_OUTPUT = "execution_output"
    ALERTS = "alerts"
    
# Helper functions for broadcasting specific events
async def broadcast_system_status(service_id: str, status: dict):
    """Broadcast system status update"""
    await manager.broadcast_to_channel(
        EventChannels.SYSTEM_STATUS,
        {
            "type": "status_update",
            "service_id": service_id,
            "status": status
        }
    )
    
async def broadcast_task_update(task: dict):
    """Broadcast task status change"""
    await manager.broadcast_to_channel(
        EventChannels.TASK_UPDATES,
        {
            "type": "task_update",
            "task": task
        }
    )
    
async def broadcast_execution_output(task_id: str, output_type: str, output: str):
    """Broadcast real-time execution output"""
    await manager.broadcast_to_channel(
        EventChannels.EXECUTION_OUTPUT,
        {
            "type": "execution_output",
            "task_id": task_id,
            "output_type": output_type,  # stdout, stderr
            "output": output
        }
    )
    
async def broadcast_queue_stats(stats: dict):
    """Broadcast queue statistics update"""
    await manager.broadcast_to_channel(
        EventChannels.QUEUE_STATS,
        {
            "type": "queue_stats",
            "stats": stats
        }
    )
    
async def broadcast_alert(level: str, message: str, details: dict = None):
    """Broadcast system alert"""
    await manager.broadcast_to_channel(
        EventChannels.ALERTS,
        {
            "type": "alert",
            "level": level,  # info, warning, error, critical
            "message": message,
            "details": details or {}
        }
    )
