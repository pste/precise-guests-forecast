import redis.asyncio as redis
from core.config import settings


class RedisStreamService:
    """Gestisce la pubblicazione di frame sullo stream Redis."""

    def __init__(self, client: redis.Redis) -> None:
        self._client = client

    @classmethod
    async def create(cls, url: str) -> "RedisStreamService":
        client = await redis.from_url(url, decode_responses=False)
        return cls(client)

    async def push_frame(
        self,
        source_id: str,
        captured_at: str,
        received_at: str,
        image_bytes: bytes,
    ) -> str:
        """
        Pubblica un frame sullo stream Redis.
        Restituisce l'ID del messaggio assegnato da Redis.
        """
        msg_id = await self._client.xadd(
            settings.redis_stream_name,
            {
                b"source_id": source_id.encode(),
                b"captured_at": captured_at.encode(),
                b"received_at": received_at.encode(),
                b"image_data": image_bytes,
            },
            maxlen=settings.redis_stream_maxlen,
            approximate=True,
        )
        if isinstance(msg_id, bytes):
            return msg_id.decode()
        return str(msg_id)

    async def close(self) -> None:
        await self._client.aclose()
