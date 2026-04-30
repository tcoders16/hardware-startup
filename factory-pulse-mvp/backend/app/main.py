from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db
from app.ingest.mqtt_client import MQTTIngestor
from app.routers import anomalies, chat, machines, savings
from app.ws import manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ingestor = MQTTIngestor(broadcast=manager.broadcast)
    await ingestor.start()
    app.state.ingestor = ingestor
    log.info("FactoryPulse started.")
    try:
        yield
    finally:
        await ingestor.stop()


app = FastAPI(title="FactoryPulse API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(machines.router)
app.include_router(anomalies.router)
app.include_router(chat.router)
app.include_router(savings.router)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "version": "0.2.0"}


@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
