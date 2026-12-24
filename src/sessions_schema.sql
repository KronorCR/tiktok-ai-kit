-- sessions_schema.sql
-- Schema para almacenar sesiones del frontend en Turso.
-- Reemplaza el almacenamiento JSON en Cloudflare R2.

-- Tabla principal de sesiones
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY NOT NULL,
    nombre_proyecto TEXT DEFAULT '',
    modo TEXT CHECK(modo IN ('nueva_historia', 'remake', 'segunda_parte', NULL)),
    idea_inicial TEXT DEFAULT '',
    video_referencia TEXT,
    idioma TEXT DEFAULT 'es-419',
    duracion_modo TEXT DEFAULT 'largo',
    duracion_s INTEGER DEFAULT 72,
    estilo_id TEXT,
    estilo_custom_imagen TEXT,
    estilo_custom_notas TEXT DEFAULT '',
    run_id TEXT,
    motor TEXT DEFAULT 'ollama',
    paso_actual TEXT DEFAULT 'inicio',
    tesis_editada TEXT DEFAULT '',
    breakdown_editado INTEGER DEFAULT 0,  -- boolean: 0=false, 1=true
    personajes_editados INTEGER DEFAULT 0,
    nota_coherencia_grupal TEXT DEFAULT '',
    titulo_elegido TEXT DEFAULT '',
    descripcion_portada TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Índices para búsquedas rápidas
CREATE INDEX IF NOT EXISTS idx_sessions_nombre ON sessions(nombre_proyecto);
CREATE INDEX IF NOT EXISTS idx_sessions_modo ON sessions(modo);
CREATE INDEX IF NOT EXISTS idx_sessions_paso ON sessions(paso_actual);
CREATE INDEX IF NOT EXISTS idx_sessions_updated ON sessions(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_estilo ON sessions(estilo_id);

-- Pasos completados (relación N:M con sessions)
CREATE TABLE IF NOT EXISTS sessions_pasos_completos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    paso_id TEXT NOT NULL,
    completed_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
    UNIQUE(session_id, paso_id)
);

CREATE INDEX IF NOT EXISTS idx_pasos_session ON sessions_pasos_completos(session_id);

-- Personajes completos (relación 1:N con sessions)
CREATE TABLE IF NOT EXISTS personajes_completos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    nombre TEXT NOT NULL,
    especie TEXT NOT NULL CHECK(especie != '' AND especie != 'N/A'),  -- Previene P4
    rol TEXT,
    descripcion TEXT,
    prompt_visual_final TEXT NOT NULL CHECK(
        prompt_visual_final LIKE '%white background%' OR 
        prompt_visual_final LIKE '%pure white background%' OR
        prompt_visual_final LIKE '%fondo blanco%'
    ),  -- Previene P6: Validar separación personaje/escenario
    ancla_consistencia TEXT,
    imagen_path TEXT,
    orden INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_personajes_session ON personajes_completos(session_id);
CREATE INDEX IF NOT EXISTS idx_personajes_nombre ON personajes_completos(nombre);

-- Escenarios completos (relación 1:N con sessions)
CREATE TABLE IF NOT EXISTS escenarios_completos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    nombre TEXT NOT NULL,
    lugar_base TEXT,
    descripcion_visual TEXT,
    prompt_visual_final TEXT NOT NULL CHECK(
        prompt_visual_final NOT LIKE '%white background%' AND
        prompt_visual_final NOT LIKE '%fondo blanco%'
    ),  -- Previene P6: Escenarios NO deben tener fondo blanco
    imagen_path TEXT,
    orden INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_escenarios_session ON escenarios_completos(session_id);

-- Datos grandes: ficha_maestra, estilo_data, versiones, breakdown (JSON comprimido)
CREATE TABLE IF NOT EXISTS sessions_data_blobs (
    session_id TEXT PRIMARY KEY NOT NULL,
    ficha_maestra TEXT,  -- JSON de ficha
    estilo_data TEXT,    -- JSON de estilo
    versiones_generadas TEXT,  -- JSON array de versiones
    excluded_angles TEXT,  -- JSON array de ángulos excluidos
    version_elegida TEXT,  -- JSON de version elegida
    l7a_titulos TEXT,  -- JSON de títulos L7
    breakdown TEXT,  -- JSON de breakdown completo
    personajes_borrador TEXT,  -- JSON array antes de completar
    escenarios_borrador TEXT,  -- JSON array antes de completar
    planos_con_prompts TEXT,  -- JSON array de planos
    hashtags TEXT,  -- JSON array de hashtags
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

-- Tabla de respaldo R2 (mantener sincronización)
CREATE TABLE IF NOT EXISTS sessions_r2_backup (
    session_id TEXT PRIMARY KEY NOT NULL,
    r2_key TEXT NOT NULL,  -- sessions/{session_id}.json
    last_synced_at TEXT DEFAULT (datetime('now')),
    sync_status TEXT CHECK(sync_status IN ('synced', 'pending', 'failed')) DEFAULT 'synced',
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_r2_backup_status ON sessions_r2_backup(sync_status);
CREATE INDEX IF NOT EXISTS idx_r2_backup_synced ON sessions_r2_backup(last_synced_at DESC);

-- Trigger: actualizar updated_at automáticamente
CREATE TRIGGER IF NOT EXISTS update_sessions_timestamp 
AFTER UPDATE ON sessions
FOR EACH ROW
BEGIN
    UPDATE sessions SET updated_at = datetime('now') WHERE session_id = NEW.session_id;
END;

-- Vista para listar sesiones (compatible con listar_sesiones_guardadas)
CREATE VIEW IF NOT EXISTS v_sessions_list AS
SELECT 
    s.session_id,
    s.nombre_proyecto,
    COALESCE(s.modo, 'sin modo') as modo,
    COALESCE(s.estilo_id, 'sin estilo') as estilo_id,
    s.paso_actual,
    s.updated_at,
    COUNT(DISTINCT p.id) as num_personajes,
    COUNT(DISTINCT e.id) as num_escenarios
FROM sessions s
LEFT JOIN personajes_completos p ON s.session_id = p.session_id
LEFT JOIN escenarios_completos e ON s.session_id = e.session_id
GROUP BY s.session_id
ORDER BY s.updated_at DESC;
