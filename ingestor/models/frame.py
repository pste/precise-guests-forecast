from pydantic import BaseModel, field_validator
from datetime import datetime


class FrameIngest(BaseModel):
    """Payload di un frame inviato da una sorgente video."""

    source_id: str
    """Identificatore della sorgente (deve corrispondere a un record nella tabella sources)."""

    timestamp: datetime
    """Timestamp ISO 8601 di quando il frame è stato catturato dalla sorgente."""

    image_base64: str
    """Immagine codificata in base64 (JPEG o PNG)."""

    @field_validator("source_id")
    @classmethod
    def source_id_non_vuoto(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("source_id non può essere vuoto")
        return v.strip()

    @field_validator("image_base64")
    @classmethod
    def immagine_non_vuota(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("image_base64 non può essere vuoto")
        return v.strip()


class FrameIngestResponse(BaseModel):
    """Risposta restituita dopo l'accettazione di un frame."""

    msg_id: str
    """ID del messaggio nello stream Redis."""

    source_id: str
    age_seconds: float
    """Età del frame in secondi al momento della ricezione."""
