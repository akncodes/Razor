"""
ReviveAI — WebSocket Connection Manager
Manages all active WebSocket connections and broadcasts real-time updates.
"""
import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self):
        # All active dashboard connections
        self._connections: list[WebSocket] = []
        # Case-specific connections: case_id → [WebSocket]
        self._case_connections: dict[str, list[WebSocket]] = {}

    # ── Connection lifecycle ──────────────────────────────────────────────────

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)
        logger.info("Dashboard WebSocket connected. Total: %d", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket) if hasattr(self._connections, "discard") else None
        if websocket in self._connections:
            self._connections.remove(websocket)
        # Remove from case connections
        for case_id in list(self._case_connections.keys()):
            if websocket in self._case_connections[case_id]:
                self._case_connections[case_id].remove(websocket)
            if not self._case_connections[case_id]:
                del self._case_connections[case_id]
        logger.info("WebSocket disconnected. Total: %d", len(self._connections))

    async def connect_case(self, websocket: WebSocket, case_id: str) -> None:
        await websocket.accept()
        if case_id not in self._case_connections:
            self._case_connections[case_id] = []
        self._case_connections[case_id].append(websocket)
        logger.info("Case %s WebSocket connected.", case_id)

    def disconnect_case(self, websocket: WebSocket, case_id: str) -> None:
        if case_id in self._case_connections:
            try:
                self._case_connections[case_id].remove(websocket)
            except ValueError:
                pass

    # ── Broadcasting ─────────────────────────────────────────────────────────

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a message to all connected dashboard clients."""
        data = json.dumps(message, default=str)
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_to_case(self, case_id: str, message: dict[str, Any]) -> None:
        """Send a message to all clients subscribed to a specific case."""
        data = json.dumps(message, default=str)
        dead: list[WebSocket] = []
        for ws in list(self._case_connections.get(case_id, [])):
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_case(ws, case_id)

    async def send_personal(self, websocket: WebSocket, message: dict[str, Any]) -> None:
        """Send a message to a single client."""
        try:
            await websocket.send_text(json.dumps(message, default=str))
        except Exception as e:
            logger.warning("Failed to send personal WS message: %s", e)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


# Singleton instance
ws_manager = WebSocketManager()
