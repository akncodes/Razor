"""
ReviveAI — FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.database import create_tables
from app.api import events, recovery, analytics
from app.websocket.manager import ws_manager

# ─────────────────────────────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("reviveai")


# ─────────────────────────────────────────────────────────────────────────────
# Lifespan
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("ReviveAI starting up...")
    await create_tables()
    logger.info("Database tables verified.")
    yield
    logger.info("ReviveAI shutting down.")


# ─────────────────────────────────────────────────────────────────────────────
# App Factory
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="ReviveAI — Revenue Recovery OS",
    description="AI-powered payment failure recovery platform for Razorpay merchants.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────────────────────
# Routers
# ─────────────────────────────────────────────────────────────────────────────

app.include_router(events.router)
app.include_router(recovery.router)
app.include_router(analytics.router)


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    """Main dashboard real-time feed."""
    await ws_manager.connect(websocket)
    try:
        # Send welcome + current connection count
        await ws_manager.send_personal(websocket, {
            "type": "CONNECTED",
            "message": "ReviveAI real-time feed active.",
            "connections": ws_manager.connection_count,
        })
        while True:
            # Keep connection alive — wait for client pings
            data = await websocket.receive_text()
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@app.websocket("/ws/recovery/{case_id}")
async def websocket_case(websocket: WebSocket, case_id: str):
    """Case-specific real-time feed."""
    await ws_manager.connect_case(websocket, case_id)
    try:
        await ws_manager.send_personal(websocket, {
            "type": "CONNECTED",
            "case_id": case_id,
            "message": f"Subscribed to case {case_id}.",
        })
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect_case(websocket, case_id)


# ─────────────────────────────────────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "ws_connections": ws_manager.connection_count,
    }


@app.get("/", tags=["System"])
async def root():
    return {"message": "ReviveAI API", "docs": "/docs"}
