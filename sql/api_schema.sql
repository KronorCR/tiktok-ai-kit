-- ============================================
-- SCHEMA FASE 9: API REST
-- Base de datos: Turso (libSQL compatible)
-- ============================================

-- Tabla de API keys
CREATE TABLE IF NOT EXISTS api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used_at TIMESTAMP,
    requests_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    scopes TEXT DEFAULT '["videos:read","videos:write"]',
    expires_at TIMESTAMP
);

-- Índice para búsqueda rápida por key
CREATE INDEX IF NOT EXISTS idx_api_keys_key ON api_keys(key);
CREATE INDEX IF NOT EXISTS idx_api_keys_active ON api_keys(is_active);

-- Tabla de trabajos de video (async)
CREATE TABLE IF NOT EXISTS video_jobs (
    id TEXT PRIMARY KEY,  -- UUID
    api_key_id INTEGER,
    status TEXT NOT NULL, -- pending|processing|completed|failed
    mode TEXT NOT NULL,   -- nueva_historia|remake|segunda_parte
    request_data TEXT,    -- JSON del request completo
    result_path TEXT,     -- Path al video final
    error TEXT,           -- Error message si failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (api_key_id) REFERENCES api_keys(id)
);

-- Índices para video_jobs
CREATE INDEX IF NOT EXISTS idx_video_jobs_status ON video_jobs(status);
CREATE INDEX IF NOT EXISTS idx_video_jobs_api_key ON video_jobs(api_key_id);
CREATE INDEX IF NOT EXISTS idx_video_jobs_created ON video_jobs(created_at);

-- Comentarios
-- api_keys: Almacena las API keys generadas
-- video_jobs: Cola de trabajos de generación de videos
