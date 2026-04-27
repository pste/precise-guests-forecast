import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from routers import ingest
from services.redis_stream import RedisStreamService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connessione a Redis all'avvio
    app.state.redis = await RedisStreamService.create(settings.redis_url)
    logging.getLogger(__name__).info(
        "Connesso a Redis — stream: %s", settings.redis_stream_name
    )
    yield
    # Chiusura connessione allo spegnimento
    await app.state.redis.close()


app = FastAPI(
    title="Precise Guests Forecast — Ingestor",
    description="Riceve frame dalle sorgenti video e li pubblica su Redis per il detector.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(ingest.router)


@app.get("/health", tags=["health"])
async def health() -> dict:
    """Verifica che il servizio sia attivo."""
    return {"status": "ok"}
