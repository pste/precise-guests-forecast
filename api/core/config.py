from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Richieste: devono essere impostate tramite variabile d'ambiente o .env
    database_url: str
    redis_url: str

    # Canale Redis Pub/Sub da cui ricevere i risultati del detector
    redis_results_channel: str = "counts:updates"

    # Numero massimo di snapshot restituiti nelle query storiche
    history_max_records: int = 1000

    class Config:
        env_file = ".env"


settings = Settings()
