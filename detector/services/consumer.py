import asyncio
import logging
from collections.abc import Callable, Awaitable
from typing import Any

import redis.asyncio as redis

from core.config import settings

logger = logging.getLogger(__name__)


class RedisConsumer:
    """
    Consumer del Redis Stream 'frames:incoming'.
    Usa consumer groups per garantire che ogni frame venga processato una sola volta
    e per permettere retry in caso di errore (messaggio non ackato rimane pending).
    """

    def __init__(self, redis_url: str) -> None:
        self._url = redis_url
        self._client: redis.Redis | None = None

    async def connect(self) -> None:
        self._client = await redis.from_url(self._url, decode_responses=False)
        await self._ensure_group()

    async def _ensure_group(self) -> None:
        """Crea il consumer group se non esiste già."""
        try:
            await self._client.xgroup_create(
                settings.redis_stream_name,
                settings.redis_consumer_group,
                id="0",        # processa anche i messaggi già presenti
                mkstream=True, # crea lo stream se non esiste
            )
            logger.info(
                "Consumer group '%s' creato su stream '%s'",
                settings.redis_consumer_group,
                settings.redis_stream_name,
            )
        except redis.ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise
            # Il gruppo esiste già, nessun problema

    async def run(self, handler: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        """
        Loop principale: legge messaggi dallo stream e invoca il handler.
        Fa xack solo in caso di successo; in caso di errore il messaggio
        rimane pending e verrà riletto al prossimo avvio.
        """
        logger.info("Consumer avviato — in attesa di frame...")

        while True:
            try:
                messages = await self._client.xreadgroup(
                    groupname=settings.redis_consumer_group,
                    consumername=settings.redis_consumer_name,
                    streams={settings.redis_stream_name: ">"},
                    count=1,
                    block=5000,  # attende 5s se non ci sono messaggi nuovi
                )

                if not messages:
                    continue

                for _stream, msgs in messages:
                    for msg_id, fields in msgs:
                        try:
                            await handler(fields)
                            await self._client.xack(
                                settings.redis_stream_name,
                                settings.redis_consumer_group,
                                msg_id,
                            )
                        except Exception:
                            logger.exception(
                                "Errore processando frame msg_id=%s — non ackato (retry al prossimo avvio)",
                                msg_id,
                            )

            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Errore nel consumer loop, riprovo tra 5s")
                await asyncio.sleep(5)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
