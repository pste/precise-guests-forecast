from datetime import datetime

from fastapi import APIRouter, Query, Request

from models.schemas import CountSnapshotResponse, CurrentCountResponse

router = APIRouter(prefix="/counts", tags=["conteggi"])


@router.get("/current", response_model=CurrentCountResponse)
async def get_current_count(request: Request) -> CurrentCountResponse:
    """Restituisce lo snapshot più recente (conteggio attuale)."""
    row = await request.app.state.db.get_latest_snapshot()

    if not row:
        return CurrentCountResponse(
            recorded_at=None,
            global_unique_count=0,
            source_counts={},
            window_minutes=0,
        )

    return CurrentCountResponse(
        recorded_at=row["recorded_at"],
        global_unique_count=row["global_unique_count"],
        source_counts=row["source_counts"],
        window_minutes=row["window_minutes"],
    )


@router.get("/history", response_model=list[CountSnapshotResponse])
async def get_history(
    request: Request,
    from_dt: datetime | None = Query(None, description="Data inizio (ISO 8601)"),
    to_dt: datetime | None = Query(None, description="Data fine (ISO 8601)"),
    limit: int = Query(200, ge=1, le=1000),
) -> list[CountSnapshotResponse]:
    """Restituisce lo storico degli snapshot in un intervallo di tempo."""
    rows = await request.app.state.db.list_snapshots(from_dt, to_dt, limit)
    return [
        CountSnapshotResponse(
            id=r["id"],
            recorded_at=r["recorded_at"],
            window_minutes=r["window_minutes"],
            global_unique_count=r["global_unique_count"],
            source_counts=r["source_counts"],
        )
        for r in rows
    ]
