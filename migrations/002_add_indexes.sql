-- Migración 002: Índices para optimizar queries
-- Fecha: 2026-12-17
-- Propósito: Acelerar búsquedas y filtros en producción

-- api_keys: búsqueda por key (auth en cada request)
CREATE INDEX IF NOT EXISTS idx_api_keys_key ON api_keys(key);
CREATE INDEX IF NOT EXISTS idx_api_keys_active ON api_keys(is_active) WHERE is_active = 1;

-- videos_generados: búsqueda por created_at (listados recientes)
CREATE INDEX IF NOT EXISTS idx_videos_created_at ON videos_generados(created_at DESC);

-- videos_generados: búsqueda por status (filtrar completados/en proceso)
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos_generados(status);

-- videos_generados: compound index para listados paginados por usuario
-- (si tuviéramos user_id, sería: CREATE INDEX idx_videos_user_created ON videos_generados(user_id, created_at DESC);)

-- metricas_llm: búsqueda por timestamp (reportes por período)
CREATE INDEX IF NOT EXISTS idx_metricas_timestamp ON metricas_llm(timestamp DESC);

-- metricas_llm: compound index para filtrar por provider + período
CREATE INDEX IF NOT EXISTS idx_metricas_provider_time ON metricas_llm(provider, timestamp DESC);

-- metricas_llm: sum de tokens por período (dashboard de costos)
CREATE INDEX IF NOT EXISTS idx_metricas_tokens ON metricas_llm(timestamp DESC, tokens_usados);

-- ANALYZE para actualizar estadísticas del query planner
ANALYZE;
