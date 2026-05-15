"""WebSocket endpoint for real-time prediction updates."""
import logging
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict

logger = logging.getLogger(__name__)
websocket_router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections."""

    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, channel: str = "default"):
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = []
        self.active_connections[channel].append(websocket)
        logger.info(f"WebSocket connected to channel: {channel}")

    def disconnect(self, websocket: WebSocket, channel: str = "default"):
        if channel in self.active_connections:
            self.active_connections[channel] = [
                ws for ws in self.active_connections[channel] if ws != websocket
            ]

    async def broadcast(self, message: dict, channel: str = "default"):
        if channel in self.active_connections:
            for ws in self.active_connections[channel]:
                try:
                    await ws.send_json(message)
                except Exception:
                    self.disconnect(ws, channel)

    async def send_to(self, websocket: WebSocket, message: dict):
        await websocket.send_json(message)


manager = ConnectionManager()


@websocket_router.websocket("/ws/predictions")
async def prediction_websocket(websocket: WebSocket):
    """Real-time prediction results stream."""
    await manager.connect(websocket, "predictions")
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                # Echo back with acknowledgment
                await manager.send_to(websocket, {
                    "type": "ack",
                    "message": f"Received: {msg.get('type', 'unknown')}",
                })
            except json.JSONDecodeError:
                await manager.send_to(websocket, {"type": "error", "message": "Invalid JSON"})
    except WebSocketDisconnect:
        manager.disconnect(websocket, "predictions")


@websocket_router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """Real-time dashboard updates stream."""
    await manager.connect(websocket, "dashboard")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, "dashboard")
