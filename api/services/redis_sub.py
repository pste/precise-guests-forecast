import asyncio
import json
import logging
from collections.abc import Callable, Awaitable

import redis.asyncio as redis

from core.config import settings

logger = logging.getLogger(__name__)


class RedisSubscriber:
    """
    Sottoscrizione al canale Redis Pub/Sub 'counts:updates'.
    Ogni messaggio pubblicato dal detector viene inoltrato ai callback registrati
    (tipicamente la funzione di broadcast WebSocket).
    """

    def __init__(self) -> None:
        self._client: redis.Redis | None = None
        self._callbacks: list[Callable[[dict], Awaitable[None]]] = []

    async def connect(self, redis_url: str) -> None:
        self._client = await redis.from_url(redis_url, decode_responses=True)
        logger.info("Subscriber Redis connesso")

    def on_message(self, callback: Callable[[dict], Awaitable[None]]) -> None:
        """Registra un callback invocato per ogni messaggio ricevuto."""
        self._callbacks.append(callback)

    async def listen(self) -> None:
        """Loop di ascolto — gira finché il task non viene cancellato."""
        pubsub = self._client.pubsub()
        await pubsub.subscribe(settings.redis_results_channel)
        logger.info("In ascolto su canale '%s'", settings.redis_results_channel)

        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                try:
                    data = json.loads(message["data"])
                    for cb in self._callbacks:
                        await cb(data)
                except json.JSONDecodeError:
                    logger.warning("Messaggio non valido ricevuto: %s", message["data"])
                except Exception:
                    logger.exception("Errore nel callback del subscriber")
        except asyncio.CancelledError:
            await pubsub.unsubscribe(settings.redis_results_channel)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
