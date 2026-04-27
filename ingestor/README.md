# ingestor — Ricevitore frame

Servizio FastAPI che funge da punto di ingresso per le immagini provenienti dalle sorgenti video
(Raspberry Pi, telecamere locali, ecc.).

Il suo unico compito è **ricevere, validare e accodare** i frame su Redis Stream.
Non esegue analisi e non persiste immagini.

## Responsabilità

1. Ricevere frame via HTTP POST (JSON con immagine base64)
2. Verificare che il timestamp del frame non sia troppo vecchio
3. Pubblicare il frame sullo stream Redis `frames:incoming`
4. Rispondere `202 Accepted` con l'ID del messaggio Redis

## API

### `POST /ingest/`

Invia un frame da elaborare.

**Body (JSON):**

```json
{
  "source_id": "cam-ingresso",
  "timestamp": "2026-04-27T10:00:00Z",
  "image_base64": "<immagine JPEG o PNG codificata in base64>"
}
```

**Risposta `202 Accepted`:**

```json
{
  "msg_id": "1745712000001-0",
  "source_id": "cam-ingresso",
  "age_seconds": 0.42
}
```

**Errori:**

| Codice | Causa                                                        |
|--------|--------------------------------------------------------------|
| `400`  | `image_base64` non è base64 valido                          |
| `422`  | Frame più vecchio di `MAX_FRAME_AGE_SECONDS` (default 120s)  |

### `GET /health`

Verifica che il servizio sia attivo.

## Struttura

```
ingestor/
├── main.py               # Entry point FastAPI, gestione lifespan
├── core/
│   └── config.py         # Variabili d'ambiente (pydantic-settings)
├── models/
│   └── frame.py          # Schema request/response
├── routers/
│   └── ingest.py         # Route POST /ingest/
├── services/
│   └── redis_stream.py   # Client Redis Stream
├── requirements.txt
└── Dockerfile
```

## Variabili d'ambiente

| Variabile               | Default               | Descrizione                                   |
|-------------------------|-----------------------|-----------------------------------------------|
| `REDIS_URL`             | `redis://localhost:6379` | URL del broker Redis                        |
| `MAX_FRAME_AGE_SECONDS` | `120`                 | Età massima frame accettati (secondi)         |
| `REDIS_STREAM_NAME`     | `frames:incoming`     | Nome dello stream Redis                       |
| `REDIS_STREAM_MAXLEN`   | `500`                 | Numero massimo di messaggi nello stream       |

## Esempio di invio dal Raspberry Pi

```python
import requests
import base64
from datetime import datetime, timezone

with open("frame.jpg", "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()

requests.post("http://<minipc-ip>:8001/ingest/", json={
    "source_id": "rpi-sala",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "image_base64": img_b64,
})
```
