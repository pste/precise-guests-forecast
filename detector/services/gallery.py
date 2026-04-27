import asyncio
import logging
import uuid
from datetime import datetime, timezone, timedelta

import chromadb
import numpy as np

from core.config import settings

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "persons"


class GalleryService:
    """
    Gestisce la gallery degli embedding ReID in ChromaDB.

    La gallery è una finestra temporale scorrevole: gli embedding più vecchi
    di EMBEDDING_TTL_MINUTES vengono eliminati periodicamente.
    Ogni embedding ha metadati {source_id, first_seen, last_seen}.
    """

    def __init__(self, chroma_url: str) -> None:
        host, port = self._parse_url(chroma_url)
        self._client = chromadb.HttpClient(host=host, port=port)
        self._collection = self._client.get_or_create_collection(
            name=_COLLECTION_NAME,
            # distanza coseno: 0 = identici, 1 = ortogonali
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "Connesso a ChromaDB — collection '%s' con %d embedding",
            _COLLECTION_NAME,
            self._collection.count(),
        )

    @staticmethod
    def _parse_url(url: str) -> tuple[str, int]:
        """Estrae host e porta da un URL tipo 'http://chromadb:8000'."""
        url = url.replace("http://", "").replace("https://", "")
        parts = url.split(":")
        host = parts[0]
        port = int(parts[1]) if len(parts) > 1 else 8000
        return host, port

    def match_or_add(
        self, embedding: np.ndarray, source_id: str
    ) -> tuple[str, bool]:
        """
        Cerca nella gallery un embedding simile.

        Restituisce (person_id, is_new):
        - is_new=True  → persona non vista prima nella finestra temporale
        - is_new=False → persona già presente, aggiorna last_seen
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        emb_list = embedding.tolist()

        # Cerca il nearest neighbor nella gallery
        if self._collection.count() > 0:
            results = self._collection.query(
                query_embeddings=[emb_list],
                n_results=1,
                include=["distances", "metadatas"],
            )
            distances = results["distances"][0]
            ids = results["ids"][0]

            if distances and distances[0] <= settings.reid_distance_threshold:
                # Match trovato: aggiorna last_seen e restituisce l'ID esistente
                person_id = ids[0]
                self._collection.update(
                    ids=[person_id],
                    metadatas=[{
                        **results["metadatas"][0][0],
                        "last_seen": now_iso,
                        "source_id": source_id,
                    }],
                )
                return person_id, False

        # Nessun match: nuova persona
        person_id = str(uuid.uuid4())
        self._collection.add(
            embeddings=[emb_list],
            ids=[person_id],
            metadatas=[{
                "source_id": source_id,
                "first_seen": now_iso,
                "last_seen": now_iso,
            }],
        )
        return person_id, True

    def global_count(self) -> int:
        """Numero di persone uniche presenti nella gallery (finestra attiva)."""
        return self._collection.count()

    def cleanup_expired(self) -> int:
        """
        Rimuove dalla gallery gli embedding più vecchi di EMBEDDING_TTL_MINUTES.
        Restituisce il numero di embedding eliminati.
        """
        cutoff = (
            datetime.now(timezone.utc) - timedelta(minutes=settings.embedding_ttl_minutes)
        ).isoformat()

        try:
            # Recupera tutti gli ID con last_seen precedente al cutoff
            results = self._collection.get(
                where={"last_seen": {"$lt": cutoff}},
                include=["metadatas"],
            )
            expired_ids = results["ids"]

            if expired_ids:
                self._collection.delete(ids=expired_ids)
                logger.info(
                    "Rimossi %d embedding scaduti dalla gallery (TTL %d min)",
                    len(expired_ids),
                    settings.embedding_ttl_minutes,
                )
            return len(expired_ids)

        except Exception:
            logger.exception("Errore durante la pulizia della gallery")
            return 0

    async def cleanup_loop(self) -> None:
        """Task asincrono che esegue la pulizia periodica degli embedding scaduti."""
        logger.info(
            "Cleanup loop avviato — intervallo %ds", settings.cleanup_interval_seconds
        )
        while True:
            await asyncio.sleep(settings.cleanup_interval_seconds)
            await asyncio.to_thread(self.cleanup_expired)
