from datetime import datetime
from pydantic import BaseModel


# ── Sorgenti ──────────────────────────────────────────────────────────────────

class SourceCreate(BaseModel):
    id: str
    name: str
    type: str = "http_post"
    zone: str | None = None
    max_frame_age_seconds: int = 120


class SourceUpdate(BaseModel):
    name: str | None = None
    zone: str | None = None
    max_frame_age_seconds: int | None = None
    active: bool | None = None


class SourceResponse(BaseModel):
    id: str
    name: str
    type: str
    zone: str | None
    max_frame_age_seconds: int
    active: bool
    created_at: datetime


# ── Conteggi ──────────────────────────────────────────────────────────────────

class CountSnapshotResponse(BaseModel):
    id: str
    recorded_at: datetime
    window_minutes: int
    global_unique_count: int
    source_counts: dict[str, int]


class CurrentCountResponse(BaseModel):
    """Conteggio più recente disponibile."""
    recorded_at: datetime | None
    global_unique_count: int
    source_counts: dict[str, int]
    window_minutes: int


# ── WebSocket ─────────────────────────────────────────────────────────────────

class CountUpdate(BaseModel):
    """Messaggio inviato via WebSocket ai client connessi."""
    source_id: str
    captured_at: str
    persons_detected: int
    global_unique_count: int
    source_counts: dict[str, int]
