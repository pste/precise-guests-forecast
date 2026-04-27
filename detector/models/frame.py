from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PersonDetection:
    """Singola persona rilevata in un frame."""

    bbox: tuple[int, int, int, int]
    """Bounding box (x1, y1, x2, y2) in pixel."""

    confidence: float
    """Confidence score di YOLO (0-1)."""

    embedding: list[float] = field(default_factory=list)
    """Embedding ReID estratto dal crop della persona."""

    person_id: str | None = None
    """ID univoco assegnato dopo il matching con la gallery ChromaDB."""

    is_new: bool = False
    """True se questa persona non era presente nella gallery (nuovo individuo)."""


@dataclass
class FrameResult:
    """Risultato completo dell'analisi di un frame."""

    source_id: str
    captured_at: datetime
    received_at: datetime
    processed_at: datetime

    detections: list[PersonDetection] = field(default_factory=list)
    """Lista delle persone rilevate nel frame."""

    persons_detected: int = 0
    """Numero totale di bounding box rilevati da YOLO."""

    unique_persons_in_frame: int = 0
    """Persone uniche in questo frame dopo deduplicazione ReID."""

    global_unique_count: int = 0
    """Persone uniche globali nella finestra temporale corrente."""

    error: str | None = None
    """Messaggio di errore se l'analisi ha fallito."""
