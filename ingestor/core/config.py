from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Richiesta: deve essere impostata tramite variabile d'ambiente o .env
    redis_url: str

    # Età massima di un frame: frame più vecchi vengono scartati prima di accodarli
    max_frame_age_seconds: int = 120

    # Nome dello stream Redis su cui vengono pubblicati i frame
    redis_stream_name: str = "frames:incoming"

    # Lunghezza massima dello stream (frame più vecchi vengono rimossi automaticamente)
    redis_stream_maxlen: int = 500

    class Config:
        env_file = ".env"


settings = Settings()
