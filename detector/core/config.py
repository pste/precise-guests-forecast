from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Richieste: devono essere impostate tramite variabile d'ambiente o .env
    database_url: str
    redis_url: str
    chroma_url: str

    # Modello YOLO da usare (n=nano è il più leggero, ottimo per CPU)
    yolo_model: str = "yolov8n.pt"

    # Confidence minima per considerare valida una detection di persona
    yolo_confidence: float = 0.4

    # Modello ReID (boxmot scarica automaticamente i pesi al primo utilizzo)
    reid_model: str = "osnet_x0_25_msmt17.pt"

    # Soglia di similarità coseno (0-1): sopra questa soglia = stessa persona.
    # Valore intuitivo: 0.75 = "75% simili". Convertito in distanza coseno internamente.
    reid_similarity_threshold: float = 0.75

    # Minuti dopo cui un embedding viene rimosso dalla gallery
    embedding_ttl_minutes: int = 60

    # Ogni quanti secondi pulire gli embedding scaduti dalla gallery
    cleanup_interval_seconds: int = 300

    # Frame più vecchi di N secondi vengono scartati senza analisi
    max_frame_age_seconds: int = 120

    # Nome stream Redis da consumare
    redis_stream_name: str = "frames:incoming"
    redis_consumer_group: str = "detector-group"
    redis_consumer_name: str = "detector-1"

    # Canale Redis Pub/Sub su cui pubblicare i risultati per l'API
    redis_results_channel: str = "counts:updates"

    @property
    def reid_distance_threshold(self) -> float:
        """Soglia in distanza coseno (= 1 - similarità), usata internamente da ChromaDB."""
        return 1.0 - self.reid_similarity_threshold

    class Config:
        env_file = ".env"


settings = Settings()
