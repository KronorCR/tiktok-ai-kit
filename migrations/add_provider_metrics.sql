-- Migration: add_provider_metrics.sql
-- Agregar tabla provider_metrics para tracking de métricas LLM
-- Fecha: 2025-01-XX
-- Aplicar con: sqlite3 data/db/viral.db < migrations/add_provider_metrics.sql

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
-- Índices para queries del dashboard
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp   ON provider_metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_provider    ON provider_metrics(provider);
CREATE INDEX IF NOT EXISTS idx_metrics_step        ON provider_metrics(step_name);
CREATE INDEX IF NOT EXISTS idx_metrics_proyecto    ON provider_metrics(proyecto_id);
CREATE INDEX IF NOT EXISTS idx_metrics_session     ON provider_metrics(session_id);
CREATE INDEX IF NOT EXISTS idx_metrics_composite   ON provider_metrics(timestamp, provider, step_name);

