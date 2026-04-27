import logging
from datetime import datetime

import asyncpg

logger = logging.getLogger(__name__)


class DatabaseService:
    """Query di lettura su PostgreSQL per l'API."""

    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self, dsn: str) -> None:
        self._pool = await asyncpg.create_pool(dsn, min_size=1, max_size=10)
        logger.info("Pool PostgreSQL creato (API)")

    # ── Sorgenti ──────────────────────────────────────────────────────────────

    async def list_sources(self) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            "SELECT id::text, name, type, zone, max_frame_age_seconds, active, created_at "
            "FROM sources ORDER BY created_at DESC"
        )

    async def get_source(self, source_id: str) -> asyncpg.Record | None:
        return await self._pool.fetchrow(
            "SELECT id::text, name, type, zone, max_frame_age_seconds, active, created_at "
            "FROM sources WHERE id = $1::uuid",
            source_id,
        )

    async def create_source(
        self, source_id: str, name: str, type_: str, zone: str | None, max_age: int
    ) -> asyncpg.Record:
        return await self._pool.fetchrow(
            """
            INSERT INTO sources (id, name, type, zone, max_frame_age_seconds)
            VALUES ($1::uuid, $2, $3, $4, $5)
            RETURNING id::text, name, type, zone, max_frame_age_seconds, active, created_at
            """,
            source_id, name, type_, zone, max_age,
        )

    async def update_source(self, source_id: str, **fields) -> asyncpg.Record | None:
        """Aggiorna i campi non-null passati come kwargs."""
        allowed = {"name", "zone", "max_frame_age_seconds", "active"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return await self.get_source(source_id)

        set_clause = ", ".join(f"{k} = ${i+2}" for i, k in enumerate(updates))
        values = [source_id] + list(updates.values())

        return await self._pool.fetchrow(
            f"""
            UPDATE sources SET {set_clause}
            WHERE id = $1::uuid
            RETURNING id::text, name, type, zone, max_frame_age_seconds, active, created_at
            """,
            *values,
        )

    # ── Conteggi ──────────────────────────────────────────────────────────────

    async def get_latest_snapshot(self) -> asyncpg.Record | None:
        return await self._pool.fetchrow(
            """
            SELECT id::text, recorded_at, window_minutes, global_unique_count, source_counts
            FROM count_snapshots
            ORDER BY recorded_at DESC
            LIMIT 1
            """
        )

    async def list_snapshots(
        self,
        from_dt: datetime | None,
        to_dt: datetime | None,
        limit: int,
    ) -> list[asyncpg.Record]:
        conditions = []
        params: list = []

        if from_dt:
            params.append(from_dt)
            conditions.append(f"recorded_at >= ${len(params)}")
        if to_dt:
            params.append(to_dt)
            conditions.append(f"recorded_at <= ${len(params)}")

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        return await self._pool.fetch(
            f"""
            SELECT id::text, recorded_at, window_minutes, global_unique_count, source_counts
            FROM count_snapshots
            {where}
            ORDER BY recorded_at DESC
            LIMIT ${len(params)}
            """,
            *params,
        )

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
