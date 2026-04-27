import base64
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, status

from models.frame import FrameIngest, FrameIngestResponse
from core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post(
    "/",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=FrameIngestResponse,
    summary="Riceve un frame da una sorgente video",
)
async def ingest_frame(request: Request, payload: FrameIngest) -> FrameIngestResponse:
    """
    Accetta un frame in formato base64 con il timestamp di cattura.

    - Scarta il frame se è più vecchio di `MAX_FRAME_AGE_SECONDS`
    - Pubblica il frame sullo stream Redis per il detector
    - Non persiste l'immagine su disco
    """
    now = datetime.now(timezone.utc)
    captured_at = payload.timestamp.astimezone(timezone.utc)
    age_seconds = (now - captured_at).total_seconds()

    if age_seconds > settings.max_frame_age_seconds:
        logger.warning(
            "Frame scartato da '%s': età %.1fs > max %ds",
            payload.source_id,
            age_seconds,
            settings.max_frame_age_seconds,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Frame troppo vecchio: {age_seconds:.1f}s "
                f"(massimo consentito: {settings.max_frame_age_seconds}s)"
            ),
        )

    try:
        image_bytes = base64.b64decode(payload.image_base64, validate=True)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Immagine non valida: base64 malformato",
        )

    msg_id = await request.app.state.redis.push_frame(
        source_id=payload.source_id,
        captured_at=captured_at.isoformat(),
        received_at=now.isoformat(),
        image_bytes=image_bytes,
    )

    logger.info(
        "Frame accettato da '%s' — msg_id=%s, età=%.1fs",
        payload.source_id,
        msg_id,
        age_seconds,
    )

    return FrameIngestResponse(
        msg_id=msg_id,
        source_id=payload.source_id,
        age_seconds=round(age_seconds, 2),
    )
