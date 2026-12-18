-- Migración 003: Scopes y permisos en API keys
-- Fecha: 2026-12-18
-- Propósito: Control granular de permisos por API key

-- Agregar columna scopes (JSON array)
-- Formato: ["videos:read", "videos:write", "metrics:read", "admin:*"]
ALTER TABLE api_keys ADD COLUMN scopes TEXT DEFAULT '["videos:*", "metrics:read"]';

-- Agregar columna rate_limit_override (personalizar límites)
-- Formato: {"videos:generate": 100, "videos:list": 500}
-- NULL = usar límites por defecto
ALTER TABLE api_keys ADD COLUMN rate_limit_override TEXT DEFAULT NULL;

-- Agregar columna expires_at (opcional, para keys temporales)
ALTER TABLE api_keys ADD COLUMN expires_at TEXT DEFAULT NULL;

-- Agregar columna last_rotated_at
ALTER TABLE api_keys ADD COLUMN last_rotated_at TEXT DEFAULT NULL;

-- Agregar columna metadata (extra info)
-- Formato: {"purpose": "mobile-app", "owner": "team-frontend"}
ALTER TABLE api_keys ADD COLUMN metadata TEXT DEFAULT '{}';

-- Índice para buscar por expiration
CREATE INDEX IF NOT EXISTS idx_api_keys_expires ON api_keys(expires_at) WHERE expires_at IS NOT NULL;

-- Actualizar keys existentes con scopes por defecto (admin tiene todo)
UPDATE api_keys 
SET scopes = '["admin:*"]' 
WHERE name LIKE '%admin%' OR name LIKE '%master%';

-- Keys normales tienen acceso limitado
UPDATE api_keys 
SET scopes = '["videos:read", "videos:write", "metrics:read"]' 
WHERE scopes = '["videos:*", "metrics:read"]';

-- ANALYZE para actualizar estadísticas
ANALYZE;
