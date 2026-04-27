-- Up Migration

-- Metadati dei frame ricevuti dall'ingestor, senza immagini (privacy)
CREATE TABLE frame_events (
  id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id        UUID         NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
  captured_at      TIMESTAMPTZ  NOT NULL,
  received_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  processed_at     TIMESTAMPTZ,
  status           VARCHAR(20)  NOT NULL DEFAULT 'pending',
  persons_detected INTEGER,
  discard_reason   VARCHAR(200)
);

ALTER TABLE frame_events
  ADD CONSTRAINT frame_events_status_check
    CHECK (status IN ('pending', 'processing', 'completed', 'stale', 'error'));

COMMENT ON TABLE  frame_events                  IS 'Metadati dei frame ricevuti, senza immagini (privacy)';
COMMENT ON COLUMN frame_events.source_id        IS 'Sorgente che ha inviato il frame';
COMMENT ON COLUMN frame_events.captured_at      IS 'Timestamp del frame dichiarato dalla sorgente';
COMMENT ON COLUMN frame_events.received_at      IS 'Quando l''ingestor ha ricevuto il frame';
COMMENT ON COLUMN frame_events.processed_at     IS 'Quando il detector ha completato l''analisi (null se non ancora processato)';
COMMENT ON COLUMN frame_events.status           IS 'Stato: pending, processing, completed, stale, error';
COMMENT ON COLUMN frame_events.persons_detected IS 'Numero di persone rilevate da YOLO (null se non ancora processato)';
COMMENT ON COLUMN frame_events.discard_reason   IS 'Motivazione dello scarto se status è stale o error';

-- Indice per recuperare velocemente i frame di una sorgente ordinati per data
CREATE INDEX frame_events_source_captured_idx ON frame_events (source_id, captured_at);

-- Indice parziale: il detector cerca solo frame in attesa di elaborazione
CREATE INDEX frame_events_pending_idx ON frame_events (status) WHERE status = 'pending';

-- Down Migration

DROP TABLE IF EXISTS frame_events;
