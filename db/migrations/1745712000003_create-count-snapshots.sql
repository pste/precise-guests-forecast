-- Up Migration

-- Snapshot periodici del conteggio persone uniche per finestra temporale scorrevole
CREATE TABLE count_snapshots (
  id                   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  recorded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  window_minutes       INTEGER     NOT NULL,
  global_unique_count  INTEGER     NOT NULL DEFAULT 0,
  source_counts        JSONB       NOT NULL DEFAULT '{}'
);

COMMENT ON TABLE  count_snapshots                      IS 'Snapshot periodici del conteggio persone uniche per finestra temporale';
COMMENT ON COLUMN count_snapshots.recorded_at          IS 'Quando è stato registrato lo snapshot';
COMMENT ON COLUMN count_snapshots.window_minutes       IS 'Ampiezza della finestra temporale usata per il calcolo';
COMMENT ON COLUMN count_snapshots.global_unique_count  IS 'Persone uniche globali nella finestra (dopo deduplicazione ReID cross-camera)';
COMMENT ON COLUMN count_snapshots.source_counts        IS 'Conteggi per sorgente: {"cam-01": 3, "cam-02": 2}';

-- Indice temporale per recuperare snapshot in un range di date
CREATE INDEX count_snapshots_recorded_at_idx ON count_snapshots (recorded_at);

-- Down Migration

DROP TABLE IF EXISTS count_snapshots;
