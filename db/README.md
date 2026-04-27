# db — Migrations PostgreSQL

Gestione dello schema del database tramite [node-pg-migrate](https://github.com/salsita/node-pg-migrate).

## Struttura

```
db/
├── migrations/
│   ├── 1745712000001_create-sources.sql         # Tabella sorgenti video
│   ├── 1745712000002_create-frame-events.sql    # Tabella eventi frame ricevuti
│   └── 1745712000003_create-count-snapshots.sql # Tabella snapshot conteggi
├── database.json     # Configurazione node-pg-migrate (sql: true)
├── package.json
└── Dockerfile
```

## Schema

### `sources`
Registro delle sorgenti video (telecamere, RPi, ecc.).

| Colonna                  | Tipo         | Descrizione                                       |
|--------------------------|--------------|---------------------------------------------------|
| `id`                     | UUID PK      | Identificatore univoco                            |
| `name`                   | varchar(100) | Nome leggibile (es. "Ingresso Nord")              |
| `type`                   | varchar(20)  | Tipo: `rtsp`, `http_post`, `local`                |
| `zone`                   | varchar(100) | Zona fisica (usata per raggruppare i conteggi)    |
| `max_frame_age_seconds`  | integer      | Scarta frame più vecchi di N secondi              |
| `active`                 | boolean      | Se la sorgente è attiva                           |
| `created_at`             | timestamptz  | Data di registrazione                             |

### `frame_events`
Metadati di ogni frame ricevuto (senza immagine, per privacy).

| Colonna            | Tipo         | Descrizione                                       |
|--------------------|--------------|---------------------------------------------------|
| `id`               | UUID PK      | Identificatore univoco                            |
| `source_id`        | UUID FK      | Riferimento alla sorgente                         |
| `captured_at`      | timestamptz  | Timestamp del frame inviato dalla sorgente        |
| `received_at`      | timestamptz  | Timestamp di ricezione dall'ingestor              |
| `processed_at`     | timestamptz  | Timestamp di completamento analisi (nullable)     |
| `status`           | varchar(20)  | `pending`, `processing`, `completed`, `stale`, `error` |
| `persons_detected` | integer      | Numero persone rilevate da YOLO (nullable)        |
| `discard_reason`   | varchar(200) | Motivazione scarto se status=stale/error          |

### `count_snapshots`
Snapshot periodici del conteggio globale (finestra scorrevole).

| Colonna              | Tipo        | Descrizione                                         |
|----------------------|-------------|-----------------------------------------------------|
| `id`                 | UUID PK     | Identificatore univoco                              |
| `recorded_at`        | timestamptz | Quando è stato registrato lo snapshot               |
| `window_minutes`     | integer     | Ampiezza della finestra temporale usata             |
| `global_unique_count`| integer     | Persone uniche globali nella finestra               |
| `source_counts`      | jsonb       | Conteggi per sorgente `{"cam-01": 3, "cam-02": 2}` |

## Uso manuale (fuori Docker)

```bash
npm install
DATABASE_URL=postgres://pcuser:pcpassword@localhost:5432/precise_guests_forecast npm run migrate
```

## Aggiungere una migration

```bash
npm run migrate:create -- --name nome-della-migration
```

Il file generato sarà un `.sql` con la struttura:

```sql
-- Up Migration

-- SQL qui ...

-- Down Migration

-- SQL qui ...
```
