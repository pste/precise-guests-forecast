import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from routers import counts, sources, ws
from services.database import DatabaseService
from services.redis_sub import RedisSubscriber

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connessione al DB
    db = DatabaseService()
    await db.connect(settings.database_url)
    app.state.db = db

    # Subscriber Redis: riceve i risultati del detector e li inoltra via WebSocket
    subscriber = RedisSubscriber()
    await subscriber.connect(settings.redis_url)
    subscriber.on_message(ws.manager.broadcast)

    # Avvia il loop di ascolto Redis in background
    listen_task = asyncio.create_task(subscriber.listen())

    yield

    listen_task.cancel()
    await subscriber.close()
    await db.close()


app = FastAPI(
    title="Precise Guests Forecast — API",
    description="API REST e WebSocket per la dashboard di stima visitatori.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sources.router)
app.include_router(counts.router)
app.include_router(ws.router)


@app.get("/health", tags=["health"])
async def health() -> dict:
    """Verifica che il servizio sia attivo."""
    return {"status": "ok"}
