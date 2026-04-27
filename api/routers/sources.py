import logging

from fastapi import APIRouter, HTTPException, Request, status

from models.schemas import SourceCreate, SourceResponse, SourceUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sources", tags=["sorgenti"])


@router.get("/", response_model=list[SourceResponse])
async def list_sources(request: Request) -> list[SourceResponse]:
    """Restituisce tutte le sorgenti registrate."""
    rows = await request.app.state.db.list_sources()
    return [SourceResponse(**dict(r)) for r in rows]


@router.get("/{source_id}", response_model=SourceResponse)
async def get_source(source_id: str, request: Request) -> SourceResponse:
    """Dettaglio di una singola sorgente."""
    row = await request.app.state.db.get_source(source_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Sorgente '{source_id}' non trovata")
    return SourceResponse(**dict(row))


@router.post("/", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
async def create_source(payload: SourceCreate, request: Request) -> SourceResponse:
    """Registra una nuova sorgente."""
    row = await request.app.state.db.create_source(
        source_id=payload.id,
        name=payload.name,
        type_=payload.type,
        zone=payload.zone,
        max_age=payload.max_frame_age_seconds,
    )
    logger.info("Sorgente creata: %s (%s)", payload.id, payload.name)
    return SourceResponse(**dict(row))


@router.patch("/{source_id}", response_model=SourceResponse)
async def update_source(
    source_id: str, payload: SourceUpdate, request: Request
) -> SourceResponse:
    """Aggiorna una sorgente esistente (solo i campi forniti)."""
    row = await request.app.state.db.update_source(
        source_id,
        **payload.model_dump(exclude_none=True),
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"Sorgente '{source_id}' non trovata")
    return SourceResponse(**dict(row))
