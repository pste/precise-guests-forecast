# Precise Guests Forecast

Sistema di stima del numero di visitatori basato su visione artificiale (YOLOv8 + ReID cross-camera).

## Architettura

```
[Telecamera locale / RPi]
        │ HTTP POST (immagine + timestamp)
        ▼
   [ingestor]  ──── Redis Stream ────▶  [detector]
                                              │
                                         YOLO + ReID
                                              │
                                    ┌─────────┴──────────┐
                                    ▼                     ▼
                               [postgres]            [chromadb]
                               (conteggi)            (embeddings)
                                    │
                               Redis Pub/Sub
                                    │
                                    ▼
                                   [api]  ──── WebSocket ────▶  [web]
```

## Componenti

| Cartella   | Tecnologia        | Ruolo                                               |
|------------|-------------------|-----------------------------------------------------|
| `ingestor` | FastAPI (Python)  | Riceve frame via HTTP POST, li mette su Redis       |
| `detector` | Python            | Consuma Redis, esegue YOLO + ReID, scrive risultati |
| `api`      | FastAPI (Python)  | Legge DB, espone REST + WebSocket al frontend       |
| `web`      | Vue 3 + Vite      | Dashboard live dei conteggi                         |
| `db`       | Node.js           | Migrations PostgreSQL (node-pg-migrate)             |

Servizi infrastrutturali (immagini Docker ufficiali): PostgreSQL, Redis, ChromaDB.

## Avvio rapido

Ogni servizio ha il proprio `.env.dist` nella sua cartella. Copiarlo in `.env` prima del primo avvio:

```bash
cp ingestor/.env.dist ingestor/.env
cp detector/.env.dist detector/.env
cp api/.env.dist       api/.env
cp db/.env.dist        db/.env

# modifica i file .env se necessario (es. cambiare password DB)

docker compose up --build
```

Servizi esposti:
- `http://localhost:3000` — Frontend Vue
- `http://localhost:8001` — Ingestor API
- `http://localhost:8002` — API backend
- `http://localhost:8900` — ChromaDB (debug)

## Inviare un frame di test

```bash
# Converti un'immagine in base64 e invia all'ingestor
IMAGE_B64=$(base64 -w 0 foto.jpg)
curl -X POST http://localhost:8001/ingest/ \
  -H "Content-Type: application/json" \
  -d "{
    \"source_id\": \"cam-01\",
    \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",
    \"image_base64\": \"$IMAGE_B64\"
  }"
```

## Configurazione

Ogni servizio ha il proprio `.env.dist` con le variabili descritte e commentate:

| File                  | Variabili principali                                          |
|-----------------------|---------------------------------------------------------------|
| `ingestor/.env.dist`  | `REDIS_URL`, `MAX_FRAME_AGE_SECONDS`, `REDIS_STREAM_MAXLEN`  |
| `detector/.env.dist`  | connessioni, `YOLO_MODEL`, `REID_SIMILARITY_THRESHOLD`, TTL  |
| `api/.env.dist`       | `REDIS_URL`, `DATABASE_URL`, `HISTORY_MAX_RECORDS`           |
| `db/.env.dist`        | `DATABASE_URL`                                               |

In Docker le connessioni (`REDIS_URL`, `DATABASE_URL`, `CHROMA_URL`) vengono
sovrascritte dal compose con gli indirizzi interni dei container.

## Privacy

Le immagini transitano esclusivamente in memoria (Redis) e vengono eliminate dopo l'analisi.
Nessuna immagine viene persistita su disco. Gli embedding ReID sono conservati per la durata
della finestra temporale configurata (`EMBEDDING_TTL_MINUTES`), poi eliminati automaticamente.
