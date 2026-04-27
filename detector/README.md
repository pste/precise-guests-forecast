# detector — Analisi frame con YOLO + ReID

Worker Python che consuma i frame dallo stream Redis, esegue la detection con YOLOv8
e identifica le persone uniche attraverso ReID cross-camera con ChromaDB.

## Pipeline di analisi

```
Redis Stream 'frames:incoming'
        │
        ▼
[1] Validazione timestamp        ← scarta frame troppo vecchi
        │
        ▼
[2] Decodifica immagine (JPEG/PNG → numpy BGR)
        │
        ▼
[3] YOLOv8n detection            ← trova bounding box persone (classe 0)
        │
        ▼
[4] ReID embedding extraction    ← OSNet x0.25 su ogni crop persona
        │
        ▼
[5] Gallery matching (ChromaDB)  ← cosine similarity → stessa persona o nuova?
        │
        ▼
[6] Scrittura PostgreSQL         ← aggiorna frame_events + count_snapshots
        │
        ▼
[7] Pub/Sub Redis                ← notifica l'API del nuovo conteggio
```

## ReID cross-camera

Il cuore del sistema è la **gallery**: un indice ChromaDB con cosine distance
che contiene gli embedding di tutte le persone viste nella finestra temporale.

- Ogni persona nuova viene aggiunta con `first_seen` e `last_seen`
- Se arriva un embedding simile (distanza ≤ soglia), si aggiorna solo `last_seen`
- Un task periodico elimina gli embedding con `last_seen` > TTL

Questo garantisce che la stessa persona ripresa da telecamere diverse
venga contata una sola volta nel totale globale.

## Struttura

```
detector/
├── main.py                       # Entry point asincrono
├── core/
│   └── config.py                 # Variabili d'ambiente
├── models/
│   └── frame.py                  # Dataclass PersonDetection, FrameResult
├── services/
│   ├── consumer.py               # Redis Stream consumer con consumer group
│   ├── pipeline.py               # Orchestratore: coordina tutti i servizi
│   ├── yolo_detector.py          # Wrapper YOLOv8
│   ├── reid_service.py           # Wrapper boxmot ReID (OSNet)
│   ├── gallery.py                # Gallery ChromaDB con TTL automatico
│   ├── database.py               # Scrittura su PostgreSQL
│   └── publisher.py              # Pubblicazione risultati su Redis Pub/Sub
├── requirements.txt
└── Dockerfile
```

## Variabili d'ambiente

| Variabile                    | Default                    | Descrizione                                     |
|------------------------------|----------------------------|-------------------------------------------------|
| `REDIS_URL`                  | `redis://localhost:6379`   | URL Redis                                       |
| `DATABASE_URL`               | `postgres://...`           | Connection string PostgreSQL                    |
| `CHROMA_URL`                 | `http://localhost:8000`    | URL ChromaDB                                    |
| `YOLO_MODEL`                 | `yolov8n.pt`               | Modello YOLO (n=nano, s=small, m=medium)        |
| `YOLO_CONFIDENCE`            | `0.4`                      | Confidence minima detection                     |
| `REID_MODEL`                 | `osnet_x0_25_msmt17.pt`    | Modello ReID                                    |
| `REID_DISTANCE_THRESHOLD`    | `0.25`                     | Soglia distanza coseno (≡ similarity ≥ 0.75)    |
| `EMBEDDING_TTL_MINUTES`      | `60`                       | Finestra temporale gallery                      |
| `CLEANUP_INTERVAL_SECONDS`   | `300`                      | Frequenza pulizia embedding scaduti             |
| `MAX_FRAME_AGE_SECONDS`      | `120`                      | Età massima frame accettati                     |

## Note sui modelli

**YOLO**: `yolov8n.pt` viene pre-scaricato nel Dockerfile.

**ReID**: `osnet_x0_25_msmt17.pt` viene scaricato da boxmot al primo avvio.
Monta un volume Docker su `/root/.cache` per non riscaricarlo ad ogni restart:

```yaml
detector:
  volumes:
    - model_cache:/root/.cache
```
