-- Up Migration

-- Sorgenti video registrate nel sistema
CREATE TABLE sources (
  id                    UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
  name                  VARCHAR(100) NOT NULL,
  type                  VARCHAR(20)  NOT NULL,
  zone                  VARCHAR(100),
  max_frame_age_seconds INTEGER      NOT NULL DEFAULT 120,
  active                BOOLEAN      NOT NULL DEFAULT true,
  created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

ALTER TABLE sources
  ADD CONSTRAINT sources_type_check CHECK (type IN ('rtsp', 'http_post', 'local'));

COMMENT ON TABLE  sources                         IS 'Sorgenti video registrate nel sistema';
COMMENT ON COLUMN sources.name                    IS 'Nome leggibile della sorgente, es. "Ingresso Nord"';
COMMENT ON COLUMN sources.type                    IS 'Tipo di sorgente: rtsp, http_post, local';
COMMENT ON COLUMN sources.zone                    IS 'Zona fisica: sorgenti nella stessa zona vengono aggregate nel conteggio';
COMMENT ON COLUMN sources.max_frame_age_seconds   IS 'Frame più vecchi di N secondi vengono scartati dall''ingestor';
COMMENT ON COLUMN sources.active                  IS 'Se false, i frame da questa sorgente vengono ignorati';

-- Indice per cercare sorgenti per zona
CREATE INDEX sources_zone_idx ON sources (zone);

-- Down Migration

DROP TABLE IF EXISTS sources;
