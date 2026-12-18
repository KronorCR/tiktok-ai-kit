# API Scopes - TikTok AI Kit

Control granular de permisos por API key (Fase 10.3).

---

## Scopes Disponibles

### Videos

| Scope | Descripción | Endpoints |
|-------|-------------|-----------|
| `videos:read` | Listar y consultar videos | `GET /api/videos`, `GET /api/videos/{id}` |
| `videos:write` | Generar nuevos videos | `POST /api/videos/generate` |
| `videos:delete` | Eliminar videos | `DELETE /api/videos/{id}` |
| `videos:*` | Acceso completo a videos | Todos los endpoints de videos |

### Métricas

| Scope | Descripción | Endpoints |
|-------|-------------|-----------|
| `metrics:read` | Consultar métricas de uso | `GET /api/metrics/*` |

### Admin

| Scope | Descripción | Endpoints |
|-------|-------------|-----------|
| `admin:health` | Ver dashboard de salud | `GET /api/admin/health/dashboard` |
| `admin:logs` | Ver logs del sistema | `GET /api/admin/logs` |
| `admin:keys` | Gestionar API keys | `POST /api/keys/rotate`, `GET /api/keys/info` |
| `admin:*` | Acceso admin completo | Todos los endpoints admin |

### Wildcard

| Scope | Descripción |
|-------|-------------|
| `*` | Acceso completo a toda la API (super-admin) |

---

## Crear API Key con Scopes

### Desde Turso Shell

```sql
-- Key básica (solo lectura)
INSERT INTO api_keys (key, name, scopes, is_active) VALUES (
  'tiktok_abc123...',
  'Mobile App - Read Only',
  '["videos:read", "metrics:read"]',
  1
);

-- Key con permisos de escritura
INSERT INTO api_keys (key, name, scopes, is_active) VALUES (
  'tiktok_xyz789...',
  'Backend Service',
  '["videos:read", "videos:write", "metrics:read"]',
  1
);

-- Key admin (acceso completo)
INSERT INTO api_keys (key, name, scopes, is_active) VALUES (
  'tiktok_admin456...',
  'Admin Dashboard',
  '["admin:*"]',
  1
);

-- Super-admin (acceso total)
INSERT INTO api_keys (key, name, scopes, is_active) VALUES (
  'tiktok_super000...',
  'Super Admin',
  '["*"]',
  1
);
```

---

## Validación de Scopes

### Error cuando falta scope

**Request:**
```http
POST /api/videos/generate
Authorization: Bearer tiktok_abc123...
Content-Type: application/json

{
  "topic": "Historia de Roma",
  "duration": 30
}
```

**Response (si la key solo tiene `videos:read`):**
```json
{
  "error": "Forbidden",
  "message": "Scope requerido: videos:write",
  "required_scope": "videos:write",
  "your_scopes": ["videos:read", "metrics:read"],
  "status": 403
}
```

---

## Wildcards

### Lógica de validación

```python
# User scopes: ["videos:*"]
# Required: "videos:write"
# Result: ✅ Permitido (videos:* incluye videos:write)

# User scopes: ["admin:health"]
# Required: "admin:logs"
# Result: ❌ Denegado (admin:health NO incluye admin:logs)

# User scopes: ["admin:*"]
# Required: "admin:logs"
# Result: ✅ Permitido (admin:* incluye todos los admin:*)

# User scopes: ["*"]
# Required: cualquier cosa
# Result: ✅ Permitido (acceso total)
```

---

## Rotación de Keys

### Manual

**Request:**
```http
POST /api/keys/rotate
Authorization: Bearer tiktok_old_key
```

**Response:**
```json
{
  "old_key": "tiktok_abc123...",
  "new_key": "tiktok_xyz789newkey...",
  "message": "Key rotada exitosamente",
  "rotated_at": "2026-12-18T03:00:00Z",
  "scopes": ["videos:read", "videos:write"]
}
```

**Notas:**
- La key vieja se desactiva inmediatamente
- La nueva key hereda los mismos scopes
- Límite: 10 rotaciones por hora

### Automática (futuro)

**Próximamente:**
- Rotación cada 90 días automática
- Email de alerta 7 días antes
- Grace period de 24h (ambas keys activas)

---

## Rate Limits por Scope

### Por defecto

| Scope | Límite |
|-------|--------|
| `videos:write` | 50 req/hora |
| `videos:read` | 200 req/hora |
| `metrics:read` | 200 req/hora |
| `admin:*` | Sin límite |

### Personalizado por key

```sql
-- Override de límites para una key específica
UPDATE api_keys 
SET rate_limit_override = '{"videos:write": 100, "videos:read": 500}'
WHERE key = 'tiktok_xyz789...';
```

**Response headers:**
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 99
X-RateLimit-Reset: 1703001234
```

---

## Keys Temporales

### Con expiración

```sql
-- Key que expira en 30 días
INSERT INTO api_keys (key, name, scopes, expires_at, is_active) VALUES (
  'tiktok_temp123...',
  'Demo Account',
  '["videos:read"]',
  datetime('now', '+30 days'),
  1
);
```

**Cuando expira:**
```json
{
  "error": "Forbidden",
  "message": "API key expirada el 2026-12-18T03:00:00Z",
  "status": 403
}
```

---

## Consultar Info de Key

### Request

```http
GET /api/keys/info
Authorization: Bearer tiktok_abc123...
```

### Response

```json
{
  "id": 123,
  "name": "Mobile App",
  "scopes": ["videos:read", "videos:write", "metrics:read"],
  "rate_limits": {"videos:write": 100},
  "metadata": {"purpose": "ios-app", "owner": "team-mobile"},
  "created_at": "2026-01-01T00:00:00Z",
  "last_used_at": "2026-12-18T03:00:00Z",
  "last_rotated_at": "2026-10-01T00:00:00Z",
  "expires_at": null,
  "requests_count": 1234,
  "is_active": true,
  "needs_rotation": false
}
```

**`needs_rotation`:** True si han pasado >90 días desde last_rotated_at.

---

## Migraciones

### Agregar scopes a keys existentes

```bash
# Aplicar migración 003
python scripts/apply_migrations.py
```

**Migración 003:**
- Agrega columna `scopes` (JSON array)
- Agrega columna `rate_limit_override` (JSON object)
- Agrega columna `expires_at` (ISO timestamp)
- Agrega columna `last_rotated_at` (ISO timestamp)
- Agrega columna `metadata` (JSON object)
- Actualiza keys existentes con scopes por defecto

---

## Best Practices

### Principio de mínimo privilegio

```python
# ❌ Mal: dar acceso total a todo
scopes = ["*"]

# ✅ Bien: solo lo necesario
scopes = ["videos:read", "metrics:read"]

# ✅ Mejor: separar por ambiente
# Dev key:
scopes = ["videos:*", "metrics:read", "admin:health"]

# Prod key (frontend):
scopes = ["videos:read"]

# Prod key (backend):
scopes = ["videos:write", "metrics:read"]
```

### Separar por propósito

```sql
-- Mobile App (solo lectura)
INSERT INTO api_keys (key, name, scopes, metadata) VALUES (
  'tiktok_mobile_...',
  'iOS App',
  '["videos:read"]',
  '{"purpose": "mobile-app", "platform": "ios"}'
);

-- Backend Worker (escritura)
INSERT INTO api_keys (key, name, scopes, metadata) VALUES (
  'tiktok_worker_...',
  'Video Generation Worker',
  '["videos:write", "metrics:read"]',
  '{"purpose": "worker", "type": "video-gen"}'
);

-- Dashboard (admin)
INSERT INTO api_keys (key, name, scopes, metadata) VALUES (
  'tiktok_dashboard_...',
  'Admin Dashboard',
  '["admin:*"]',
  '{"purpose": "dashboard", "owner": "ops-team"}'
);
```

### Rotar regularmente

```bash
# Cada 90 días
curl -X POST https://api.tiktok-ai.dev/api/keys/rotate \
  -H "Authorization: Bearer tiktok_old_key"
```

### Revocar inmediatamente si se compromete

```sql
-- Desactivar key comprometida
UPDATE api_keys SET is_active = 0 WHERE key = 'tiktok_compromised...';

-- Generar nueva y actualizar en la app
```

---

## Troubleshooting

### "Scope requerido: X"

**Problema:** Tu key no tiene el scope necesario.

**Solución:**
```sql
-- Agregar scope faltante
UPDATE api_keys 
SET scopes = json_insert(scopes, '$[#]', 'videos:write')
WHERE key = 'tiktok_abc123...';

-- O reemplazar completamente
UPDATE api_keys 
SET scopes = '["videos:read", "videos:write", "metrics:read"]'
WHERE key = 'tiktok_abc123...';
```

### "API key expirada"

**Problema:** La key llegó a su `expires_at`.

**Solución:**
```sql
-- Extender expiración
UPDATE api_keys 
SET expires_at = datetime('now', '+30 days')
WHERE key = 'tiktok_temp123...';

-- O quitar expiración
UPDATE api_keys 
SET expires_at = NULL
WHERE key = 'tiktok_temp123...';
```

### "API key desactivada"

**Problema:** `is_active = 0`.

**Solución:**
```sql
-- Reactivar
UPDATE api_keys SET is_active = 1 WHERE key = 'tiktok_abc123...';

-- O rotar para nueva key
-- (ver sección Rotación)
```

---

## Referencias

- [OAuth 2.0 Scopes](https://oauth.net/2/scope/)
- [GitHub API Scopes](https://docs.github.com/en/developers/apps/building-oauth-apps/scopes-for-oauth-apps)
- [Stripe API Permissions](https://stripe.com/docs/keys#limit-access)
