import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from core.config import settings
from models.frame import FrameResult, PersonDetection
from services.database import DatabaseService
from services.gallery import GalleryService
from services.publisher import RedisPublisher
from services.reid_service import ReidService
from services.yolo_detector import YoloDetector

logger = logging.getLogger(__name__)

# Conteggi per sorgente tenuti in memoria (aggiornati ad ogni frame)
_source_counts: dict[str, int] = {}


class FramePipeline:
    """
    Orchestratore dell'analisi dei frame.

    Per ogni frame ricevuto dal consumer Redis esegue in sequenza:
    1. Validazione timestamp (scarta frame troppo vecchi)
    2. Decodifica immagine
    3. YOLO detection (bounding box persone)
    4. ReID embedding extraction (per ogni crop)
    5. Gallery matching (ChromaDB — identifica persone uniche)
    6. Aggiornamento DB (frame_events + count_snapshots)
    7. Pubblicazione risultato su Redis Pub/Sub
    """

    def __init__(self) -> None:
        self._yolo: YoloDetector | None = None
        self._reid: ReidService | None = None
        self._gallery: GalleryService | None = None
        self._db: DatabaseService | None = None
        self._publisher: RedisPublisher | None = None

    async def initialize(self) -> None:
        """Carica i modelli e stabilisce le connessioni. Da chiamare prima di run()."""
        # Carica i modelli ML in un thread separato per non bloccare l'event loop
        logger.info("Inizializzazione pipeline...")

        self._yolo, self._reid = await asyncio.to_thread(self._load_models)
        self._gallery = GalleryService(settings.chroma_url)

        self._db = DatabaseService()
        await self._db.connect(settings.database_url)

        self._publisher = RedisPublisher()
        await self._publisher.connect(settings.redis_url)

        logger.info("Pipeline pronta")

    @staticmethod
    def _load_models() -> tuple[YoloDetector, ReidService]:
        """Carica YOLO e ReID (operazione CPU-bound, gira in thread pool)."""
        yolo = YoloDetector(settings.yolo_model, settings.yolo_confidence)
        reid = ReidService(settings.reid_model)
        return yolo, reid

    async def process(self, raw_fields: dict[str, Any]) -> None:
        """
        Punto di ingresso per ogni messaggio Redis.
        raw_fields contiene i campi del messaggio come bytes.
        """
        source_id = raw_fields[b"source_id"].decode()
        captured_at_str = raw_fields[b"captured_at"].decode()
        received_at_str = raw_fields[b"received_at"].decode()
        image_bytes: bytes = raw_fields[b"image_data"]

        captured_at = datetime.fromisoformat(captured_at_str)
        received_at = datetime.fromisoformat(received_at_str)
        now = datetime.now(timezone.utc)

        # Garantisce che la sorgente esista nel DB (auto-crea se necessario)
        await self._db.ensure_source(source_id)

        # Inserisce il record del frame come pending
        frame_id = await self._db.insert_frame_event(source_id, captured_at, received_at)

        # Secondo controllo di età: il frame potrebbe essersi invecchiato in coda
        age = (now - captured_at.astimezone(timezone.utc)).total_seconds()
        if age > settings.max_frame_age_seconds:
            logger.warning(
                "Frame scartato (stale) da '%s': età %.1fs", source_id, age
            )
            await self._db.update_frame_event(
                frame_id,
                status="stale",
                processed_at=now,
                discard_reason=f"frame troppo vecchio: {age:.1f}s",
            )
            return

        result = await self._analyze(source_id, captured_at, received_at, image_bytes)
        result.processed_at = now

        # Aggiorna il record del frame con i risultati
        await self._db.update_frame_event(
            frame_id,
            status="error" if result.error else "completed",
            processed_at=now,
            persons_detected=result.persons_detected,
            discard_reason=result.error,
        )

        if result.error:
            return

        # Aggiorna conteggio per sorgente in memoria
        _source_counts[source_id] = result.unique_persons_in_frame

        # Salva snapshot con conteggio globale e per sorgente
        await self._db.save_snapshot(
            window_minutes=settings.embedding_ttl_minutes,
            global_unique_count=result.global_unique_count,
            source_counts=dict(_source_counts),
        )

        # Pubblica risultato per l'API/WebSocket
        await self._publisher.publish_result(
            source_id=source_id,
            captured_at=captured_at_str,
            persons_detected=result.persons_detected,
            global_unique_count=result.global_unique_count,
            source_counts=dict(_source_counts),
        )

        logger.info(
            "Frame analizzato — source=%s, rilevate=%d, uniche_globali=%d",
            source_id,
            result.persons_detected,
            result.global_unique_count,
        )

    async def _analyze(
        self,
        source_id: str,
        captured_at: datetime,
        received_at: datetime,
        image_bytes: bytes,
    ) -> FrameResult:
        """Esegue YOLO + ReID + gallery matching in un thread pool (CPU-bound)."""
        return await asyncio.to_thread(
            self._analyze_sync, source_id, captured_at, received_at, image_bytes
        )

    def _analyze_sync(
        self,
        source_id: str,
        captured_at: datetime,
        received_at: datetime,
        image_bytes: bytes,
    ) -> FrameResult:
        """Versione sincrona dell'analisi — chiamata da to_thread."""
        result = FrameResult(
            source_id=source_id,
            captured_at=captured_at,
            received_at=received_at,
            processed_at=datetime.now(timezone.utc),
        )

        # Decodifica immagine
        image = YoloDetector.decode_image(image_bytes)
        if image is None:
            result.error = "impossibile decodificare l'immagine"
            return result

        # YOLO: trova bounding box di tutte le persone
        raw_detections = self._yolo.detect(image)
        result.persons_detected = len(raw_detections)

        if not raw_detections:
            result.global_unique_count = self._gallery.global_count()
            return result

        # ReID: estrai embedding da ogni crop
        crops = [crop for _, _, crop in raw_detections]
        embeddings = self._reid.extract(crops)

        # Gallery: match o aggiungi ogni persona
        unique_in_frame = 0
        for i, ((bbox, conf, _), embedding) in enumerate(zip(raw_detections, embeddings)):
            person_id, is_new = self._gallery.match_or_add(embedding, source_id)
            if is_new:
                unique_in_frame += 1

            result.detections.append(PersonDetection(
                bbox=bbox,
                confidence=conf,
                embedding=embedding.tolist(),
                person_id=person_id,
                is_new=is_new,
            ))

        result.unique_persons_in_frame = unique_in_frame
        result.global_unique_count = self._gallery.global_count()
        return result

    async def cleanup_loop(self) -> None:
        """Delega il loop di pulizia alla gallery."""
        await self._gallery.cleanup_loop()

    async def close(self) -> None:
        await self._db.close()
        await self._publisher.close()
