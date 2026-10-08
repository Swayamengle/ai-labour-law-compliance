from fastapi import WebSocket
from typing import Dict, List, Any
import json
import logging

logger = logging.getLogger(__name__)

class SupportWebSocketManager:
    def __init__(self):
        # Maps user_id to a list of their active WebSocket connections
        self.user_connections: Dict[int, List[WebSocket]] = {}
        # List of active admin WebSocket connections
        self.admin_connections: List[WebSocket] = []

    async def connect_user(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected to support WS. Total user connections: {len(self.user_connections[user_id])}")

    async def connect_admin(self, websocket: WebSocket):
        await websocket.accept()
        self.admin_connections.append(websocket)
        logger.info(f"Admin connected to support WS. Total admin connections: {len(self.admin_connections)}")

    def disconnect_user(self, websocket: WebSocket, user_id: int):
        if user_id in self.user_connections and websocket in self.user_connections[user_id]:
            self.user_connections[user_id].remove(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]
            logger.info(f"User {user_id} disconnected from support WS.")

    def disconnect_admin(self, websocket: WebSocket):
        if websocket in self.admin_connections:
            self.admin_connections.remove(websocket)
            logger.info("Admin disconnected from support WS.")

    async def broadcast_to_user(self, user_id: int, event_type: str, data: Any):
        payload = json.dumps({"type": event_type, "data": data}, default=str)
        if user_id in self.user_connections:
            for connection in self.user_connections[user_id]:
                try:
                    await connection.send_text(payload)
                except Exception as e:
                    logger.error(f"Error sending WS message to user {user_id}: {e}")

    async def broadcast_to_admins(self, event_type: str, data: Any):
        payload = json.dumps({"type": event_type, "data": data}, default=str)
        for connection in self.admin_connections:
            try:
                await connection.send_text(payload)
            except Exception as e:
                logger.error(f"Error sending WS message to admin: {e}")

manager = SupportWebSocketManager()
