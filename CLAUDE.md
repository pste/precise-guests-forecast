# CLAUDE.md

Questo file fornisce indicazioni a Claude Code (claude.ai/code) per lavorare in questo repository.

## Panoramica del progetto

**Precise Guests Forecast** è un sistema di stima visitatori in tempo reale basato su visione artificiale. Ogni frame video viene analizzato con YOLOv8 (rilevamento persone) e ReID cross-camera (identificazione univoca), producendo conteggi aggregati esposti via WebSocket a una dashboard Vue.

## Architettura

Il sistema è composto da cinque servizi applicativi orchestrati con Docker Compose, più tre infrastrutturali (PostgreSQL, Redis, ChromaDB):

```
[Camera / RPi]
      │ HTTP POST (immagine base64 + timestamp)
      ▼
 [ingestor]  ──── Redis Stream (frames:incoming) ────▶  [detector]
                                                              │
                                                    YOLO + ReID + ChromaDB
                                                              │
                                               ┌─────────────┴──────────────┐
                                               ▼                             ▼
                                          [postgres]                    [chromadb]
                                     (frame_events,                  (embedding ReID)
                                      count_snapshots,                 finestra TTL
                                       sources)
                                               │
                                        Redis Pub/Sub (counts:updates)
                                               │
                                              [api]  ──── WebSocket /ws/counts ────▶  [web]
```

### Servizi

| Cartella   | Tecnologia              | Porta | Ruolo                                                        |
|------------|-------------------------|-------|--------------------------------------------------------------|
| `ingestor` | FastAPI + asyncio       | 8001  | Riceve frame HTTP, li pubblica su Redis Stream               |
| `detector` | Python asyncio          | —     | Consuma Redis, esegue YOLO + ReID, scrive DB, pubblica Pub/Sub |
| `api`      | FastAPI + asyncio       | 8002  | REST + WebSocket; sottoscrive Redis Pub/Sub e fa broadcast   |
| `web`      | Vue 3 + Vite + Chart.js | 3000  | Dashboard live                                               |
| `db`       | node-pg-migrate         | —     | Job one-shot: applica le migration SQL                       |

### Flusso dati detector (`detector/services/pipeline.py`)

`FramePipeline.process()` esegue in sequenza: validazione età frame → YOLO detection → ReID embedding → `GalleryService.match_or_add()` su ChromaDB → aggiornamento `frame_events` e `count_snapshots` in Postgres → pubblicazione su Redis Pub/Sub. Le operazioni CPU-bound (modelli ML) girano in `asyncio.to_thread`.

### Schema del database (`db/migrations/`)

- **`sources`** — sorgenti video registrate; il detector le auto-crea via `ensure_source()` se non esistono
- **`frame_events`** — metadati di ogni frame (no immagini); stati: `pending → completed | stale | error`
- **`count_snapshots`** — snapshot del conteggio globale e per sorgente dopo ogni frame analizzato

### Gallery ReID (`detector/services/gallery.py`)

ChromaDB con collezione `persons`, spazio coseno. Ogni embedding ha metadati `{source_id, first_seen, last_seen}`. Il cleanup periodico rimuove embedding con `last_seen` più vecchio di `EMBEDDING_TTL_MINUTES`. I conteggi per sorgente sono tenuti in memoria (`_source_counts` dict nel pipeline) e scritti sullo snapshot ad ogni frame.

### API WebSocket (`api/routers/ws.py`)

`/ws/counts` mantiene connessioni WebSocket attive. Il `ConnectionManager.broadcast()` è registrato come callback del `RedisSubscriber` in `main.py`, quindi ogni messaggio Pub/Sub viene inoltrato a tutti i client connessi. Formato messaggio:

```json
{
  "source_id": "cam-01",
  "captured_at": "2026-04-27T10:00:00Z",
  "persons_detected": 5,
  "global_unique_count": 12,
  "source_counts": {"cam-01": 5, "cam-02": 3}
}
```

### Frontend (`web/src/`)

- `views/Dashboard.vue` — vista principale
- `components/CountChart.vue`, `CounterDisplay.vue`, `SourceList.vue` — componenti
- `services/api.js` — chiamate REST verso l'API
- `services/websocket.js` — connessione WebSocket

## Comandi di sviluppo

### Avvio completo (Docker Compose)

```bash
# Prima volta: copia gli .env
cp ingestor/.env.dist ingestor/.env
cp detector/.env.dist detector/.env
cp api/.env.dist      api/.env
cp db/.env.dist       db/.env

docker compose up --build
```

### Avvio di un singolo servizio

```bash
docker compose up --build ingestor
docker compose up --build detector
docker compose up --build api
docker compose up --build web
```

### Migration del database

```bash
# Eseguire via Docker (come fa il compose)
docker compose run --rm db

# Oppure localmente (richiede Node.js e DATABASE_URL impostata)
cd db && npm install && npm run migrate
# Nuova migration:
npm run migrate:create -- nome-della-migration
```

### Frontend in sviluppo locale

```bash
cd web && npm install && npm run dev
# Preview build:
npm run build && npm run preview
```

### Invio di un frame di test

```bash
IMAGE_B64=$(base64 -w 0 foto.jpg)
curl -X POST http://localhost:8001/ingest/ \
  -H "Content-Type: application/json" \
  -d "{\"source_id\": \"cam-01\", \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\", \"image_base64\": \"$IMAGE_B64\"}"
```

## Configurazione

Ogni servizio legge la propria configurazione tramite `pydantic-settings` (Python) dal file `.env` nella propria cartella. In Docker, le variabili di connessione (`REDIS_URL`, `DATABASE_URL`, `CHROMA_URL`) vengono sovrascritte dal compose con i nomi dei container, sovrascrivendo quelle nell'`.env`.

Variabili chiave del detector (tutte in `detector/.env`):

| Variabile                  | Default                      | Significato                                      |
|----------------------------|------------------------------|--------------------------------------------------|
| `YOLO_MODEL`               | `yolov8n.pt`                 | Modello YOLO (n=nano per CPU)                    |
| `YOLO_CONFIDENCE`          | `0.4`                        | Soglia confidence detection                      |
| `REID_MODEL`               | `osnet_x0_25_msmt17.pt`      | Modello ReID (scaricato auto da boxmot)          |
| `REID_SIMILARITY_THRESHOLD`| `0.75`                       | Soglia similarità coseno per match persona       |
| `EMBEDDING_TTL_MINUTES`    | `60`                         | Finestra temporale conteggio (minuti)            |
| `CLEANUP_INTERVAL_SECONDS` | `300`                        | Intervallo pulizia embedding scaduti             |
| `MAX_FRAME_AGE_SECONDS`    | `120`                        | Frame più vecchi vengono scartati                |
