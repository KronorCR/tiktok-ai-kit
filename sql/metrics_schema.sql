-- ============================================
-- SCHEMA FASE 8: MÉTRICAS Y A/B TESTING
-- Base de datos: Turso (libSQL compatible)
-- ============================================

-- ============================================
-- MÉTRICAS POR LLAMADA LLM
-- ============================================
CREATE TABLE IF NOT EXISTS provider_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    step_name TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT,
    tokens_in INTEGER,
    tokens_out INTEGER,
    latency_ms INTEGER,
    success INTEGER,  -- 1=ok, 0=error
    error_type TEXT,
    proyecto_id TEXT,
    session_id TEXT
);

CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON provider_metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_provider ON provider_metrics(provider);
CREATE INDEX IF NOT EXISTS idx_metrics_step ON provider_metrics(step_name);
CREATE INDEX IF NOT EXISTS idx_metrics_success ON provider_metrics(success);

-- ============================================
-- TESTS A/B
-- ============================================
CREATE TABLE IF NOT EXISTS ab_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    test_name TEXT NOT NULL,
    step_name TEXT NOT NULL,
    chain_a TEXT,  -- JSON: ["gemini", "cohere"]
    chain_b TEXT,  -- JSON: ["deepseek", "gemini"]
    prompt_hash TEXT,
    num_runs INTEGER DEFAULT 5,
    winner TEXT,
    metrics_a TEXT,  -- JSON: {latency_avg, tokens_avg, success_rate}
    metrics_b TEXT,
    completed INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_ab_step ON ab_tests(step_name);

-- ============================================
-- REGLAS DE SUGERENCIAS (APRENDIDAS)
-- ============================================
CREATE TABLE IF NOT EXISTS suggestion_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    rule_type TEXT NOT NULL,  -- 'reorder', 'swap', 'threshold', 'remove_fallback'
    condition TEXT NOT NULL,   -- JSON: {step, metric, op, value}
    action TEXT NOT NULL,      -- JSON: {type, params}
    confidence REAL,           -- 0.0-1.0
    times_applied INTEGER DEFAULT 0,
    times_correct INTEGER DEFAULT 0,
    enabled INTEGER DEFAULT 1,
    source TEXT  -- 'builtin', 'llm_extraction', 'manual'
);

CREATE INDEX IF NOT EXISTS idx_rules_enabled ON suggestion_rules(enabled);
CREATE INDEX IF NOT EXISTS idx_rules_confidence ON suggestion_rules(confidence);

-- ============================================
-- HISTORIAL DE ANÁLISIS LLM
-- ============================================
CREATE TABLE IF NOT EXISTS llm_suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    trigger_reason TEXT,  -- 'high_error_rate', 'scheduled', 'manual', 'config_change'
    metrics_snapshot TEXT,  -- JSON con métricas del momento
    suggestions TEXT,  -- JSON: [{text, reasoning, impact, priority, pattern}]
    applied INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_llm_suggestions_date ON llm_suggestions(created_at);

-- ============================================
-- FEEDBACK DE USUARIO
-- ============================================
CREATE TABLE IF NOT EXISTS suggestion_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    suggestion_id INTEGER,
    rule_id INTEGER,
    user_action TEXT,  -- 'applied', 'dismissed', 'helpful'
    result_metrics TEXT,  -- JSON: métricas después de aplicar (si aplica)
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_feedback_rule ON suggestion_feedback(rule_id);
