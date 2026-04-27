import json
import logging

import redis.asyncio as redis

from core.config import settings

logger = logging.getLogger(__name__)


class RedisPublisher:
    """
    Pubblica i risultati dell'analisi su Redis Pub/Sub.
    Il canale 'counts:updates' viene ascoltato dall'API
    che inoltra i dati ai client WebSocket.
    """

    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    async def connect(self, redis_url: str) -> None:
        self._client = await redis.from_url(redis_url, decode_responses=True)
        logger.info("Publisher Redis connesso")

    async def publish_result(
        self,
        source_id: str,
        captured_at: str,
        persons_detected: int,
        global_unique_count: int,
        source_counts: dict[str, int],
    ) -> None:
        """Pubblica il risultato di un frame analizzato."""
        payload = {
            "source_id": source_id,
            "captured_at": captured_at,
            "persons_detected": persons_detected,
            "global_unique_count": global_unique_count,
            "source_counts": source_counts,
        }
        await self._client.publish(settings.redis_results_channel, json.dumps(payload))
        logger.debug(
            "Risultato pubblicato — source=%s, persone=%d, globale=%d",
            source_id,
            persons_detected,
            global_unique_count,
        )

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
