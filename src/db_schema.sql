-- db_schema.sql -- Esquema SQLite del proyecto (§6.1 de v10)
-- Aplicar con: sqlite3 data/db/viral.db < src/db_schema.sql
-- PRAGMAs se aplican por conexión en Python (ver db.py); no van en el schema.

-- ---------------------------------------------------------------------------
-- Tabla principal de guiones virales (base del RAG y el QA)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS guiones_virales (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo_original         TEXT    NOT NULL,
    url_fuente              TEXT,
    idioma_origen           TEXT    NOT NULL DEFAULT 'es-419',
    fecha_ingesta           TEXT    NOT NULL,           -- ISO-8601
    duracion_s              INTEGER NOT NULL,
    estilo                  TEXT    NOT NULL,
    tg                      REAL,                       -- tasa de generación (tok/s), de P0-A
    pp                      REAL,                       -- prefill (tok/s)
    score_estructural       REAL,                       -- [0,1]
    score_gancho            REAL,                       -- [0,1]
    score_ritmo             REAL,                       -- [0,1]
    score_consistencia      REAL,                       -- [0,1]
    score_utilidad          REAL,                       -- [0,1]
    tags                    TEXT,                       -- JSON array
    guion_completo          TEXT    NOT NULL,
    embedding_bge_json      TEXT,                       -- JSON float[] de bge-m3
    fecha_embedding         TEXT,                       -- ISO-8601
    validado_humano         INTEGER NOT NULL DEFAULT 0, -- 0/1
    notas                   TEXT,
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Proyectos generados por el kit
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS proyectos (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id                  TEXT    NOT NULL UNIQUE,    -- UUID de la corrida
    titulo_es               TEXT,
    titulo_en               TEXT,
    idioma_origen           TEXT    NOT NULL DEFAULT 'es-419',
    idioma_destino          TEXT    NOT NULL DEFAULT 'es-419',
    duracion_objetivo_s     INTEGER NOT NULL,
    estilo                  TEXT    NOT NULL,
    plan_l1                 TEXT    NOT NULL DEFAULT 'B1',  -- 'A' | 'B1' | 'B2'
    machine_time_s          REAL    NOT NULL DEFAULT 0,
    estado                  TEXT    NOT NULL DEFAULT 'en_progreso',
    -- CHECK: estado IN ('en_progreso','completado','cancelado','error')
    checkpoint_path         TEXT,
    log_path                TEXT,
    created_at              TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Historial de kits generados (una fila por corrida completada)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS proyectos_historial (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id                  TEXT    NOT NULL REFERENCES proyectos(run_id),
    guion_completo_es       TEXT    NOT NULL,
    guion_completo_en       TEXT,
    tesis_central           TEXT,
    hook_texto              TEXT,
    hook_categoria          TEXT,
    cta_texto               TEXT,
    cta_tipo                TEXT,
    -- CHECK: cta_tipo IN ('follow','like_comentar','guardar','visitar_perfil','otro')
    score_tesis_ensamblado  REAL,
    score_anticlone_jaccard REAL,
    score_anticlone_coseno  REAL,
    anticlone_ok            INTEGER NOT NULL DEFAULT 1,  -- 0/1
    num_rehooks             INTEGER,
    duracion_real_s         REAL,
    gancho_parte2_sugerido  TEXT,                        -- NULL si no aplica
    manifest_json           TEXT,                        -- JSON completo del manifest
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Esqueletos de guion (resultados de L3a por bloque)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bloques_esqueleto (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id                  TEXT    NOT NULL REFERENCES proyectos(run_id),
    posicion                INTEGER NOT NULL,            -- orden 0-based
    tipo_bloque             TEXT    NOT NULL,            -- hook/escena/re_hook/cta
    duracion_s              INTEGER NOT NULL,
    texto_es                TEXT,
    texto_en                TEXT,
    ids_personajes          TEXT,                        -- JSON array de ids
    ids_utensilios          TEXT,                        -- JSON array de ids
    editado_humano          INTEGER NOT NULL DEFAULT 0,  -- 0/1
    score_tesis_bloque      REAL,
    regenerado              INTEGER NOT NULL DEFAULT 0,  -- 0/1
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Personajes confirmados (resultado de L3c)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS personajes (
    id                      TEXT    PRIMARY KEY,         -- P1, P2, ...
    run_id                  TEXT    NOT NULL REFERENCES proyectos(run_id),
    nombre_es               TEXT    NOT NULL,
    nombre_en               TEXT    NOT NULL,
    descripcion_es          TEXT    NOT NULL,
    descripcion_en          TEXT    NOT NULL,
    max_length_desc         INTEGER NOT NULL DEFAULT 250,
    rasgos_vestuario_es     TEXT,
    rasgos_vestuario_en     TEXT,
    prompt_negativo_en      TEXT,
    evaluacion_qa           TEXT,                        -- JSON EvaluacionPersonaje
    aprobado                INTEGER NOT NULL DEFAULT 0,  -- 0/1
    editado_humano          INTEGER NOT NULL DEFAULT 0,  -- 0/1
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Utensilios / utilería (resultado de L3a)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS utensilios (
    id_utensilio            TEXT    PRIMARY KEY,         -- U1, U2, ...
    run_id                  TEXT    NOT NULL REFERENCES proyectos(run_id),
    nombre_en               TEXT    NOT NULL,
    descripcion_en          TEXT    NOT NULL,
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Log de errores por corrida
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS errores_corrida (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id                  TEXT    NOT NULL REFERENCES proyectos(run_id),
    codigo_error            TEXT    NOT NULL,            -- ERR_* de §7.5
    etapa                   TEXT,                        -- L2, L3a, L3c, L1, L5, etc.
    intento                 INTEGER NOT NULL DEFAULT 1,
    mensaje                 TEXT,
    resuelto                INTEGER NOT NULL DEFAULT 0,  -- 0/1
    ts                      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Métricas de llamadas a proveedores LLM
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS provider_metrics (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp               TEXT    NOT NULL,            -- ISO-8601 UTC
    step_name               TEXT    NOT NULL,            -- historia, desglose, personajes, etc.
    provider                TEXT    NOT NULL,            -- gemini, deepseek, cohere
    model                   TEXT,                        -- nombre del modelo usado
    tokens_in               INTEGER NOT NULL DEFAULT 0,
    tokens_out              INTEGER NOT NULL DEFAULT 0,
    latency_ms              INTEGER NOT NULL DEFAULT 0,
    success                 INTEGER NOT NULL DEFAULT 1,  -- 0/1
    error_type              TEXT,                        -- rate_limit, auth_error, timeout, etc.
    proyecto_id             TEXT,                        -- FK a proyectos(run_id)
    session_id              TEXT,                        -- session_state de Streamlit
    created_at              TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------------
-- Índices
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_guiones_estilo     ON guiones_virales(estilo);
CREATE INDEX IF NOT EXISTS idx_guiones_idioma     ON guiones_virales(idioma_origen);
CREATE INDEX IF NOT EXISTS idx_guiones_score      ON guiones_virales(score_estructural);
CREATE INDEX IF NOT EXISTS idx_proyectos_run      ON proyectos(run_id);
CREATE INDEX IF NOT EXISTS idx_historial_run      ON proyectos_historial(run_id);
CREATE INDEX IF NOT EXISTS idx_bloques_run        ON bloques_esqueleto(run_id, posicion);
CREATE INDEX IF NOT EXISTS idx_personajes_run     ON personajes(run_id);
CREATE INDEX IF NOT EXISTS idx_utensilios_run     ON utensilios(run_id);
CREATE INDEX IF NOT EXISTS idx_errores_run        ON errores_corrida(run_id, ts);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp  ON provider_metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_provider   ON provider_metrics(provider);
CREATE INDEX IF NOT EXISTS idx_metrics_step       ON provider_metrics(step_name);
CREATE INDEX IF NOT EXISTS idx_metrics_proyecto   ON provider_metrics(proyecto_id);
CREATE INDEX IF NOT EXISTS idx_metrics_session    ON provider_metrics(session_id);
CREATE INDEX IF NOT EXISTS idx_metrics_composite  ON provider_metrics(timestamp, provider, step_name);
