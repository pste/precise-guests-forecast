import json
import logging
from datetime import datetime

import asyncpg

logger = logging.getLogger(__name__)


class DatabaseService:
    """Gestisce le scritture su PostgreSQL per frame_events e count_snapshots."""

    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self, dsn: str) -> None:
        self._pool = await asyncpg.create_pool(dsn, min_size=1, max_size=5)
        logger.info("Pool PostgreSQL creato")

    async def ensure_source(self, source_id: str) -> None:
        """
        Crea la sorgente se non esiste ancora nel registro.
        Evita errori FK quando arrivano frame da sorgenti non pre-registrate.
        """
        await self._pool.execute(
            """
            INSERT INTO sources (id, name, type, zone)
            VALUES ($1, $2, 'http_post', 'default')
            ON CONFLICT (id) DO NOTHING
            """,
            source_id,
            f"auto:{source_id}",
        )

    async def insert_frame_event(
        self,
        source_id: str,
        captured_at: datetime,
        received_at: datetime,
        status: str = "pending",
    ) -> str:
        """Inserisce un record di evento frame. Restituisce l'ID generato."""
        row = await self._pool.fetchrow(
            """
            INSERT INTO frame_events (source_id, captured_at, received_at, status)
            VALUES ($1, $2, $3, $4)
            RETURNING id::text
            """,
            source_id,
            captured_at,
            received_at,
            status,
        )
        return row["id"]

    async def update_frame_event(
        self,
        frame_id: str,
        status: str,
        processed_at: datetime | None = None,
        persons_detected: int | None = None,
        discard_reason: str | None = None,
    ) -> None:
        await self._pool.execute(
            """
            UPDATE frame_events
            SET status          = $2,
                processed_at    = $3,
                persons_detected = $4,
                discard_reason  = $5
            WHERE id = $1::uuid
            """,
            frame_id,
            status,
            processed_at,
            persons_detected,
            discard_reason,
        )

    async def save_snapshot(
        self,
        window_minutes: int,
        global_unique_count: int,
        source_counts: dict[str, int],
    ) -> None:
        """Salva uno snapshot del conteggio corrente."""
        await self._pool.execute(
            """
            INSERT INTO count_snapshots (window_minutes, global_unique_count, source_counts)
            VALUES ($1, $2, $3)
            """,
            window_minutes,
            global_unique_count,
            json.dumps(source_counts),
        )

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
