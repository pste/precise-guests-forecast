# api — Backend REST + WebSocket

Servizio FastAPI che espone le API per il frontend Vue. Legge da PostgreSQL e
riceve aggiornamenti in real-time dal detector tramite Redis Pub/Sub,
che vengono inoltrati ai client via WebSocket.

## Endpoints

### Sorgenti

| Metodo   | Path                  | Descrizione                         |
|----------|-----------------------|-------------------------------------|
| `GET`    | `/sources/`           | Lista tutte le sorgenti             |
| `GET`    | `/sources/{id}`       | Dettaglio sorgente                  |
| `POST`   | `/sources/`           | Registra una nuova sorgente         |
| `PATCH`  | `/sources/{id}`       | Aggiorna campi di una sorgente      |

### Conteggi

| Metodo   | Path                  | Descrizione                              |
|----------|-----------------------|------------------------------------------|
| `GET`    | `/counts/current`     | Snapshot più recente (conteggio attuale) |
| `GET`    | `/counts/history`     | Storico snapshot con filtri data         |

Query params per `/counts/history`: `from_dt`, `to_dt` (ISO 8601), `limit` (max 1000).

### WebSocket

| Path           | Descrizione                                     |
|----------------|-------------------------------------------------|
| `WS /ws/counts`| Stream real-time dei conteggi                   |

**Formato messaggio WebSocket:**
```json
{
  "source_id": "cam-01",
  "captured_at": "2026-04-27T10:00:00Z",
  "persons_detected": 5,
  "global_unique_count": 12,
  "source_counts": {"cam-01": 5, "cam-02": 3}
}
```

### Health

`GET /health` — verifica che il servizio sia attivo.

**Documentazione interattiva:** `http://localhost:8002/docs`

## Struttura

```
api/
├── main.py                  # Entry point, lifespan, CORS, routing
├── core/
│   └── config.py            # Variabili d'ambiente
├── models/
│   └── schemas.py           # Pydantic schemas request/response
├── routers/
│   ├── sources.py           # CRUD sorgenti
│   ├── counts.py            # Lettura conteggi e storico
│   └── ws.py                # WebSocket + ConnectionManager
├── services/
│   ├── database.py          # Query asyncpg su PostgreSQL
│   └── redis_sub.py         # Subscriber Redis Pub/Sub
├── requirements.txt
└── Dockerfile
```

## Variabili d'ambiente

| Variabile               | Default                    | Descrizione                          |
|-------------------------|----------------------------|--------------------------------------|
| `REDIS_URL`             | `redis://localhost:6379`   | URL Redis                            |
| `DATABASE_URL`          | `postgres://...`           | Connection string PostgreSQL         |
| `REDIS_RESULTS_CHANNEL` | `counts:updates`           | Canale Pub/Sub con risultati detector|
| `HISTORY_MAX_RECORDS`   | `1000`                     | Limite massimo query storico         |
