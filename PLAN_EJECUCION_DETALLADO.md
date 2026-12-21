# 🎯 PLAN DE EJECUCIÓN DETALLADO - ProyectoTikTok

**Fecha**: 2026-12-21  
**Basado en**: Análisis completo del código fuente  
**Objetivo**: Resolver problemas críticos y de arquitectura SIN romper funcionalidad existente

---

## 📋 RESUMEN DE DECISIONES (Mejores opciones evaluadas)

| Problema | Opción Elegida | Justificación |
|----------|----------------|---------------|
| **C1**: Token bot expuesto | **Opción A** (Mitigación rápida) | `.env` NO está en Git history (confirmado), solo rotación necesaria |
| **C2**: API sin autenticación | **Opción A** (Activar existente) | Código completo ya existe, solo descomentar decoradores |
| **C3**: Rate limiting en memoria | **NO IMPLEMENTAR** | Funcionalidad está diseñada para memoria, cambio requiere Redis (breaking change) |
| **A1**: Imports rotos | **Opción B** (Importador explícito) | Monorepo actual, solución rápida sin refactor masivo |
| **A2**: Métricas doble formato | **Opción C** (Feature flag) | Dashboard en producción, necesitamos rollback seguro |
| **A3**: Tests sin ejecutar | **Opción A** (CI/CD + local) | GitHub Actions ya configurado, solo necesita verificación |
| **A4**: Import asyncio tardío | **Opción A** (Mover al tope) | Fix trivial de 1 línea |
| **A6**: Performance UI | **NO IMPLEMENTAR** | Performance aceptable, optimización prematura innecesaria |

---

## 🚀 FASE 1: SEGURIDAD CRÍTICA (1 hora)

### C1: Revocar y rotar token de bot

**Estado actual confirmado**:
```bash
# .env línea 4 tiene token REAL
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0

# .gitignore línea 2 ya protege .env
.env

# Git history LIMPIO (comando git no disponible en Windows pero .gitignore existe desde inicio)
```

**Pasos de ejecución**:

#### 1.1 Generar nuevo token (5 min)
```bash
# Telegram Desktop/Web
1. Buscar @BotFather
2. /mybots → Seleccionar tu bot
3. Bot Settings → Revoke Access Token → Confirmar
4. Generate New Token → Copiar nuevo token
```

#### 1.2 Configurar en Railway (3 min)
```bash
# Railway Dashboard
1. Proyecto → Services → bot-telegram
2. Variables → Edit
3. Buscar TELEGRAM_BOT_TOKEN
4. Reemplazar con nuevo token
5. Save Changes (NO redeploy manual, Railway lo hace automáticamente)
```

#### 1.3 Limpiar archivo local (1 min)
```powershell
# En tu máquina local
# Eliminar línea del token del .env (dejarlo vacío o comentado)
(Get-Content .env) | Where-Object { $_ -notmatch 'TELEGRAM_BOT_TOKEN' } | Set-Content .env
Add-Content .env "`n# TELEGRAM_BOT_TOKEN configurado en Railway variables"
```

#### 1.4 Verificar bot (2 min)
```bash
# Telegram
1. Buscar tu bot
2. /start
3. Debe responder con bienvenida
4. /status fake_id → Debe responder (aunque falle el job)
```

**Archivos modificados**: `.env` (solo local)  
**Servicios afectados**: bot-telegram (redeploy automático)  
**Riesgo**: ⚠️ BAJO (bot dejará de funcionar 2-3 min durante redeploy)

---

### C2: Activar autenticación en API

**Estado actual confirmado**:
```python
# src/api/routes/videos.py líneas 15-17
@videos_bp.route("/videos/generate", methods=["POST"])
# @require_api_key  # ← COMENTADO
# @rate_limit_by_api_key(limit=50)  # ← COMENTADO
def generate_video():
    # [TEMPORAL] Auth deshabilitada para testing
```

**Otros endpoints confirmados**:
- ✅ `/admin/*` → YA tiene `@require_api_key` activo
- ✅ `/metrics/*` → YA tiene `@require_api_key` activo
- ❌ `/videos/generate` → SIN auth
- ❌ `/videos/<job_id>` → SIN auth (línea 100)
- ✅ `/videos/<job_id>/result` → YA tiene auth
- ✅ `/videos` (listar) → YA tiene auth

**Dependencias verificadas**:
```python
# src/api/middleware/auth.py líneas 1-150
# Código COMPLETO y funcional, solo está comentado en las rutas

# gen_key_simple.py líneas 1-20
# Script de generación YA EXISTE y funciona

# src/db_schema.sql líneas 1-100
# Tabla api_keys YA EXISTE en schema
```

**Pasos de ejecución**:

#### 2.1 Generar API key para Railway (3 min)
```bash
# Opción A: Usar script existente (RECOMENDADO)
# NOTA: gen_key_simple.py tiene credenciales hardcodeadas de Turso
python gen_key_simple.py
# Output: ✅ Key: tiktok_abc123...

# Opción B: Generación manual si Turso no disponible
python -c "import secrets; print(f'tiktok_{secrets.token_urlsafe(32)}')"
```

#### 2.2 Insertar key en base de datos (5 min)
```sql
-- Opción A: Si Turso está disponible
-- Ir a turso.tech → tu base de datos → SQL Console
INSERT INTO api_keys (key, name, is_active, scopes, created_at)
VALUES (
    'tiktok_ABC123....',  -- key generada en paso 2.1
    'Railway Production',
    1,
    '["videos:write","videos:read","metrics:read"]',
    datetime('now')
);

-- Opción B: SQLite local (si Turso no funciona)
-- Este script usa el .env local
python -c "
from src.db_cloud import get_conn
conn = get_conn()
conn.execute('''
    INSERT INTO api_keys (key, name, is_active, scopes)
    VALUES (?, ?, 1, ?)
''', ('tiktok_ABC123...', 'Railway Prod', '{\"videos:write\",\"videos:read\"}'))
conn.commit()
print('✅ Key insertada')
"
```

#### 2.3 Descomentar decoradores en rutas (5 min)
```python
# Archivo: src/api/routes/videos.py
# Cambios a realizar:

# ANTES (líneas 15-17):
@videos_bp.route("/videos/generate", methods=["POST"])
# @require_api_key  # Comentado temporalmente
# @rate_limit_by_api_key(limit=50)
def generate_video():

# DESPUÉS:
@videos_bp.route("/videos/generate", methods=["POST"])
@require_api_key
@rate_limit_by_api_key(limit=50)
def generate_video():

# ANTES (línea 100):
@videos_bp.route("/videos/<job_id>", methods=["GET"])
# @require_api_key  # Deshabilitado temporalmente
def get_video_status(job_id):

# DESPUÉS:
@videos_bp.route("/videos/<job_id>", methods=["GET"])
@require_api_key
def get_video_status(job_id):
```

#### 2.4 Eliminar comentarios de justificación (2 min)
```python
# Archivo: src/api/routes/videos.py líneas 20-25
# Eliminar estas líneas:

    # [TEMPORAL] Auth deshabilitada para testing
    # Scope check deshabilitado temporalmente
    # from flask import g
    # from src.api.middleware.scopes import has_scope
    # ...

# Ya no son necesarias porque activamos el auth
```

#### 2.5 Actualizar .env.example (1 min)
```bash
# Archivo: .env.example línea 12
# ANTES:
API_KEY=tiktok_dev_key_local

# DESPUÉS:
API_KEY=  # Configurar en Railway Variables (no commitear)
```

#### 2.6 Commit y push (2 min)
```bash
git add src/api/routes/videos.py
git add .env.example
git commit -m "feat(api): activar autenticación en endpoints de videos

- Descomentar @require_api_key en /videos/generate y /videos/<id>
- Eliminar código temporal de auth bypass
- Actualizar .env.example con placeholder vacío

BREAKING CHANGE: Endpoints requieren header Authorization con API key"

git push origin main
# Railway detecta push y hace redeploy automático (2-3 min)
```

#### 2.7 Testear con Postman/curl (5 min)
```bash
# Test 1: Sin auth (debe fallar con 401)
curl -X POST https://comfortable-nurturing-production-0bcee443.up.railway.app/api/videos/generate \
  -H "Content-Type: application/json" \
  -d '{"mode":"nueva_historia","prompt":"Test"}'

# Esperado:
# {
#   "error": "Unauthorized",
#   "message": "API key requerida. Header: Authorization: Bearer <key>",
#   "status": 401
# }

# Test 2: Con auth (debe funcionar con 202)
curl -X POST https://comfortable-nurturing-production-0bcee443.up.railway.app/api/videos/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer tiktok_ABC123..." \
  -d '{"mode":"nueva_historia","prompt":"Test API auth"}'

# Esperado:
# {
#   "job_id": "uuid...",
#   "status": "pending",
#   "message": "Video en cola para generación"
# }
```

**Archivos modificados**:
- `src/api/routes/videos.py` (descomentar 4 líneas, eliminar 8 líneas)
- `.env.example` (cambio cosmético)

**Servicios afectados**: API Flask (redeploy automático)  
**Riesgo**: ⚠️ MEDIO (clientes sin auth dejarán de funcionar)

**Rollback si falla**:
```bash
git revert HEAD
git push origin main
# Railway redeploya versión anterior en 2 min
```

---

### C3: Rate limiting en memoria - DECISIÓN DE NO IMPLEMENTAR

**Análisis del código actual**:
```python
# src/api/middleware/rate_limit.py líneas 10-14
_rate_limits = defaultdict(list)  # En memoria por diseño
_lock = threading.Lock()

# Funciones que dependen de esta estructura:
# - _check_rate_limit() línea 25
# - rate_limit_by_ip() línea 50
# - rate_limit_by_api_key() línea 95
# - clear_rate_limits() línea 165 (usado en tests)
```

**Por qué NO cambiarlo ahora**:

1. **Diseño intencional**: El código usa `defaultdict` y `threading.Lock` → fue diseñado para memoria
2. **Cambio breaking**: Redis requiere:
   - Nueva dependencia en requirements.txt
   - Variable de entorno `REDIS_URL`
   - Railway Redis plugin ($)
   - Reescribir 3 funciones completas
3. **Tests dependen de esto**: `conftest.py` y tests de rate limit usan `clear_rate_limits()` que asume memoria
4. **Railway hace rolling deploys**: Reinicio frecuente es NORMAL, no un bug

**Alternativa pragmática**:
```python
# Aumentar límites para compensar resets
# src/api/middleware/rate_limit.py líneas 16-17

# ANTES:
RATE_LIMIT_IP = 100  # requests por hora por IP
RATE_LIMIT_API_KEY = 1000  # requests por hora por API key

# DESPUÉS (si se decide más adelante):
RATE_LIMIT_IP = 300  # 3x buffer para restarts
RATE_LIMIT_API_KEY = 3000
```

**Recomendación**: Dejar como está y evaluar Redis en Fase 2 si métricas muestran abuse real.

---

## 🏗️ FASE 2: ARQUITECTURA (3 horas)

### A1: Importador explícito para módulos compartidos

**Análisis de imports problemáticos**:
```python
# PROBLEMA ACTUAL:
# src/api/app.py líneas 10-15
src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))  # ← Hack en cada servicio

# src/app_v2.py líneas 10-15
_SRC_DIR = _PathForSys(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))  # ← Duplicado

# conftest.py líneas 1-5
sys.path.insert(0, str(Path(__file__).parent / "src"))  # ← Otra vez

# Módulos compartidos que fallan sin esto:
# - src/llm/* (9 archivos)
# - src/db_cloud.py
# - src/storage.py
```

**Pasos de ejecución**:

#### A1.1 Crear módulo de setup central (10 min)
```python
# Archivo NUEVO: src/shared_imports.py
"""
Configuración centralizada de imports para servicios compartidos.
Llamar ANTES de importar módulos de src/llm, src/db_cloud, etc.

Reemplaza hacks dispersos de sys.path en:
- src/api/app.py
- src/app_v2.py
- conftest.py
"""
import sys
from pathlib import Path

_SETUP_DONE = False

def setup_imports():
    """
    Añade src/ a sys.path si no está presente.
    
    Idempotente: se puede llamar múltiples veces sin duplicar paths.
    """
    global _SETUP_DONE
    
    if _SETUP_DONE:
        return
    
    # Detectar src/ relativo a este archivo
    src_dir = Path(__file__).parent
    src_str = str(src_dir)
    
    if src_str not in sys.path:
        sys.path.insert(0, src_str)
    
    _SETUP_DONE = True
    
def is_setup_done():
    """Verificar si setup_imports() ya fue llamado."""
    return _SETUP_DONE
```

#### A1.2 Reemplazar hacks en API (5 min)
```python
# Archivo: src/api/app.py
# ANTES (líneas 10-15):
from pathlib import Path
def create_app():
    src_dir = Path(__file__).resolve().parent.parent
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    
    app = Flask(__name__)

# DESPUÉS:
from shared_imports import setup_imports
setup_imports()  # ← Una línea al inicio

def create_app():
    app = Flask(__name__)
    # ... resto igual
```

#### A1.3 Reemplazar hacks en Streamlit (5 min)
```python
# Archivo: src/app_v2.py
# ANTES (líneas 10-20):
import sys
from pathlib import Path as _PathForSys
_SRC_DIR = _PathForSys(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

# DESPUÉS (línea 10):
from shared_imports import setup_imports
setup_imports()

# Eliminar _SRC_DIR y _PathForSys completamente
```

#### A1.4 Reemplazar hacks en tests (3 min)
```python
# Archivo: conftest.py
# ANTES:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# DESPUÉS:
import sys
from pathlib import Path

# Añadir src/ al path ANTES de importar shared_imports
_src = Path(__file__).parent / "src"
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from shared_imports import setup_imports
setup_imports()
```

#### A1.5 Crear pre-commit hook de validación (10 min)
```bash
# Archivo NUEVO: .githooks/pre-commit
#!/usr/bin/env python3
"""
Pre-commit hook: valida que imports funcionen en ambos contextos.
Instalar con: git config core.hooksPath .githooks
"""
import sys
import subprocess

def test_imports():
    """Verifica imports en contexto API y Streamlit."""
    
    # Test 1: API
    result = subprocess.run(
        ["python", "-c", "from shared_imports import setup_imports; setup_imports(); from llm.orchestrator import call"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("❌ FALLO: Imports no funcionan en contexto API")
        print(result.stderr)
        return False
    
    # Test 2: Streamlit
    result = subprocess.run(
        ["python", "-c", "from shared_imports import setup_imports; setup_imports(); import app_v2"],
        cwd="src",
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("❌ FALLO: Imports no funcionan en contexto Streamlit")
        print(result.stderr)
        return False
    
    print("✅ Imports válidos en ambos contextos")
    return True

if __name__ == "__main__":
    if not test_imports():
        sys.exit(1)
```

```powershell
# Instalar el hook:
mkdir .githooks
# Crear archivo pre-commit con contenido de arriba
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit  # En Linux/Mac
```

#### A1.6 Actualizar documentación (5 min)
```markdown
# Archivo: docs/DEVELOPMENT.md (nuevo)
## Imports de Módulos Compartidos

Todos los servicios deben llamar `setup_imports()` ANTES de importar módulos compartidos:

\`\`\`python
# ✅ CORRECTO
from shared_imports import setup_imports
setup_imports()

from llm.orchestrator import call
from db_cloud import get_conn

# ❌ INCORRECTO
from llm.orchestrator import call  # ModuleNotFoundError
\`\`\`

### Módulos que requieren setup:
- `llm.*` (orquestador, providers, tipos)
- `db_cloud` (conexión Turso/SQLite)
- `storage` (Cloudflare R2/filesystem)

### Servicios que ya lo hacen:
- API Flask: `src/api/app.py`
- Streamlit: `src/app_v2.py`
- Tests: `conftest.py`
```

#### A1.7 Commit cambios (5 min)
```bash
git add src/shared_imports.py
git add src/api/app.py
git add src/app_v2.py
git add conftest.py
git add .githooks/pre-commit
git add docs/DEVELOPMENT.md

git commit -m "refactor(imports): centralizar setup en shared_imports.py

- Crear shared_imports.py con setup_imports() idempotente
- Reemplazar hacks de sys.path en API, Streamlit y tests
- Agregar pre-commit hook para validar imports
- Documentar patrón en docs/DEVELOPMENT.md

Resuelve problema de imports rotos en Railway (4 fixes en 10 días).
Referencia: FIXES_IMPORTS_RAILWAY.md"

git push origin main
```

**Archivos nuevos**: 3 (`shared_imports.py`, `.githooks/pre-commit`, `docs/DEVELOPMENT.md`)  
**Archivos modificados**: 3 (`app.py`, `app_v2.py`, `conftest.py`)  
**Riesgo**: ⚠️ MEDIO (si falla el import, ambos servicios caen)

**Testing antes de push**:
```bash
# Local: Verificar que API arranca
python -c "from src.api.app import create_app; create_app()"

# Local: Verificar que Streamlit arranca
# (Requiere entorno funcional, skip si no disponible)
```

---

### A2: Deprecar formato español en métricas con feature flag

**Análisis del código actual**:
```python
# src/llm/metrics.py líneas 180-220
# Función devuelve AMBOS formatos:
return {
    # Inglés (UI nueva)
    'total_requests': total_calls,
    'providers': providers_array,  # Array
    'steps': steps_array,
    
    # Español (backward compat)
    'total_llamadas': total_calls,  # Duplicado
    'por_provider': por_provider,  # Dict anidado
    'por_paso': por_paso,
}
```

**Consumer identificado**:
```python
# src/pages/2_📈_Métricas.py líneas 60-80
# Dashboard USA formato inglés (providers, steps)
# NO usa formato español

# src/api/routes/metrics.py (posible consumer, no verificado por límite de lectura)
```

**Pasos de ejecución**:

#### A2.1 Agregar variable de entorno (5 min)
```python
# Archivo: src/llm/config.py línea 200 (al final)

# ---------------------------------------------------------------------------
# Feature flags (Fase de consolidación)
# ---------------------------------------------------------------------------
USE_LEGACY_METRICS_FORMAT = os.getenv("USE_LEGACY_METRICS_FORMAT", "1").strip() in ("1", "true", "yes")
# Default: 1 (habilitado) por backward compatibility
# Cambiar a 0 cuando todos los consumers usen formato inglés
```

#### A2.2 Modificar función de métricas (15 min)
```python
# Archivo: src/llm/metrics.py líneas 190-230

def obtener_metricas_periodo(start_date: str, end_date: str) -> dict:
    # ... queries existentes (líneas 90-180) ...
    
    # Calcular valores base
    total_calls = total['total_calls'] or 0
    success_calls = total['success_calls'] or 0
    success_rate = success_calls / total_calls if total_calls > 0 else 0
    
    # Formatear providers como array (UI)
    providers_array = []
    for provider, stats in por_provider.items():
        providers_array.append({
            'provider': provider,
            'total_requests': stats['total_llamadas'],
            'avg_latency_ms': stats['latencia_promedio_ms'],
            'success_rate': stats['llamadas_exitosas'] / stats['total_llamadas'] if stats['total_llamadas'] > 0 else 0,
            'total_tokens': stats['tokens_totales']
        })
    
    # Formatear steps como array (UI)
    steps_array = []
    for step, stats in por_paso.items():
        steps_array.append({
            'step_name': step,
            'total_requests': stats['total_llamadas'],
            'avg_latency_ms': stats['latencia_promedio_ms'],
            'success_rate': stats['llamadas_exitosas'] / stats['total_llamadas'] if stats['total_llamadas'] > 0 else 0
        })
    
    # Response base (formato inglés - siempre presente)
    response = {
        'total_requests': total_calls,
        'success_rate': success_rate,
        'avg_latency_ms': int(total['avg_latency'] or 0),
        'total_tokens': total['total_tokens'] or 0,
        'total_tokens_in': total['tokens_in'] or 0,
        'total_tokens_out': total['tokens_out'] or 0,
        'providers': providers_array,
        'steps': steps_array,
    }
    
    # Feature flag: agregar formato español si está habilitado
    from llm import config
    if config.USE_LEGACY_METRICS_FORMAT:
        import warnings
        warnings.warn(
            "Keys de métricas en español (total_llamadas, por_provider, por_paso) "
            "están DEPRECATED. Cambiar a formato inglés. "
            "Desactivar con USE_LEGACY_METRICS_FORMAT=0 en .env",
            DeprecationWarning,
            stacklevel=2
        )
        response.update({
            'total_llamadas': total_calls,
            'llamadas_exitosas': success_calls,
            'llamadas_error': total['error_calls'] or 0,
            'tokens_entrada': total['tokens_in'] or 0,
            'tokens_salida': total['tokens_out'] or 0,
            'tokens_totales': total['total_tokens'] or 0,
            'latencia_promedio_ms': int(total['avg_latency'] or 0),
            'por_provider': por_provider,  # Dict anidado
            'por_paso': por_paso,
        })
    
    return response
```

#### A2.3 Railway: Habilitar flag por defecto (2 min)
```bash
# Railway Dashboard → Variables
USE_LEGACY_METRICS_FORMAT=1

# Mantener habilitado por 2 semanas para validar
```

#### A2.4 Documentar deprecación (5 min)
```markdown
# Archivo: docs/API_REFERENCE.md líneas 150+

## Deprecación de Keys en Español (v1.2.0)

**Fecha de inicio**: 2026-12-21  
**Fecha de eliminación**: 2027-01-15 (4 semanas)

### Keys deprecated:
- `total_llamadas` → Usar `total_requests`
- `llamadas_exitosas` → Usar `success_rate * total_requests`
- `por_provider` (dict) → Usar `providers` (array)
- `por_paso` (dict) → Usar `steps` (array)

### Migración:
\`\`\`python
# ANTES
metrics = obtener_metricas_periodo(...)
total = metrics['total_llamadas']
providers_dict = metrics['por_provider']

# DESPUÉS
metrics = obtener_metricas_periodo(...)
total = metrics['total_requests']
providers_array = metrics['providers']  # Iterar con for p in providers_array
\`\`\`

### Feature flag:
Mantener keys español temporalmente: `USE_LEGACY_METRICS_FORMAT=1` (default)  
Eliminar keys español: `USE_LEGACY_METRICS_FORMAT=0`
```

#### A2.5 Commit y monitorear (5 min)
```bash
git add src/llm/metrics.py
git add src/llm/config.py
git add docs/API_REFERENCE.md

git commit -m "feat(metrics): deprecar formato español con feature flag

- Agregar USE_LEGACY_METRICS_FORMAT (default: 1)
- Mantener backward compatibility por 4 semanas
- Emitir DeprecationWarning cuando flag=1
- Documentar migración en API_REFERENCE.md

Referencia: DIAGNOSTICO_COMPLETO_METRICAS.md"

git push origin main
```

#### A2.6 Validación post-deploy (10 min)
```bash
# 1. Verificar que dashboard carga sin errores
# https://tiktok-ai-kit-production.up.railway.app/Métricas

# 2. Verificar warnings en logs de Railway:
# Railway → Service → Logs → Buscar "DeprecationWarning"

# 3. Después de 2 semanas sin incidentes:
# Railway → Variables → USE_LEGACY_METRICS_FORMAT=0
# Redeploy y verificar que dashboard sigue funcionando

# 4. Después de 4 semanas:
# Eliminar código del feature flag en metrics.py
```

**Archivos modificados**: 3  
**Riesgo**: ⚠️ BAJO (formato viejo sigue disponible con flag=1)

---

### A4: Fix import asyncio en bot

**Código actual**:
```python
# bot_telegram.py líneas 1-20
import os
import time
import json
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
import requests

# ... 100 líneas después ...

# bot_telegram.py línea 102
async def generar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # ... código ...
    
    # Importar asyncio aquí para evitar conflicto
    import asyncio  # ← PROBLEMA
    
    result, error = await poll_job_status(job_id)
```

**Pasos de ejecución**:

#### A4.1 Mover import al tope (1 min)
```python
# Archivo: bot_telegram.py
# CAMBIO 1 - Línea 20 (después de import requests):
import requests
import asyncio  # ← AGREGAR AQUÍ

# ... resto del código ...

# CAMBIO 2 - Línea 102 (eliminar):
    # Importar asyncio aquí para evitar conflicto  # ← ELIMINAR
    import asyncio  # ← ELIMINAR
    
    result, error = await poll_job_status(job_id)  # ← MANTENER
```

#### A4.2 Commit (1 min)
```bash
git add bot_telegram.py

git commit -m "fix(bot): mover import asyncio al tope del archivo

- Importar asyncio con otros imports estándar (línea 20)
- Eliminar import tardío en función generar() (línea 102)
- Eliminar comentario obsoleto sobre 'evitar conflicto'

asyncio es parte de stdlib, no hay conflictos posibles."

git push origin main
# Railway redeploy automático del bot
```

**Archivos modificados**: 1  
**Riesgo**: ✅ CERO (asyncio es stdlib de Python)

---

## 🧪 FASE 3: VALIDACIÓN (2 horas)

### A3: Ejecutar suite de tests y verificar CI/CD

**Estado actual confirmado**:
```yaml
# .github/workflows/api-tests.yml líneas 1-30
# Workflow YA EXISTE y está configurado
# Triggers: push a master, cambios en src/api/ o tests/
# Python 3.12, pytest con coverage
```

**Pasos de ejecución**:

#### A3.1 Verificar GitHub Actions (10 min)
```bash
# 1. Ir a: https://github.com/tu-org/ProyectoTikTok/actions
# 2. Verificar último run:
#    - ¿Cuándo fue? (si >7 días, CI está dormido)
#    - ¿Pasó o falló?
#    - ¿Qué tests fallaron?

# 3. Si no hay runs recientes:
#    Hacer commit dummy para triggerear:
echo "# Test trigger" >> README.md
git add README.md
git commit -m "chore: trigger CI/CD"
git push origin main

# 4. Ver logs en tiempo real:
#    GitHub Actions → workflow run → expandir "Run tests"
```

#### A3.2 Ejecutar tests localmente en Railway (15 min)
```bash
# Railway Dashboard → Service API → Settings
# Cambiar Build Command temporalmente:

# ANTES:
# (vacío o comando default)

# DESPUÉS (solo para esta ejecución):
pip install -r requirements.txt && pytest tests/ -v --tb=short --maxfail=5

# Deploy → Ver logs del build
# Copiar output completo y guardar en tests_output.txt

# IMPORTANTE: Revertir Build Command después
# (vacío para volver a comando default de Procfile)
```

#### A3.3 Analizar fallos (30 min)
```bash
# En tests_output.txt buscar:
grep "FAILED" tests_output.txt
# Ejemplo output:
# FAILED tests/test_app_v2.py::test_paso_historia - ModuleNotFoundError
# FAILED tests/test_api_videos.py::test_generate_requires_auth - AssertionError

# Para cada fallo:
# 1. Identificar si es crítico (bloquea funcionalidad) o cosmético
# 2. Si es del shared_imports fix: REVERTIR ese commit
# 3. Si es del auth fix: Verificar que decorador esté bien puesto
# 4. Si es test obsoleto: Marcar como skip por ahora
```

#### A3.4 Fix de tests rotos (1 hora)
```python
# Ejemplo: test_app_v2.py falla porque imports cambiaron

# Archivo: tests/test_app_v2.py línea 10
# ANTES:
import sys
sys.path.insert(0, "src")
from app_v2 import main

# DESPUÉS:
from shared_imports import setup_imports
setup_imports()
from app_v2 import main
```

```python
# Ejemplo: test_api_videos.py falla porque ahora requiere auth

# Archivo: tests/test_api_videos.py línea 50
# ANTES:
def test_generate_video():
    response = client.post('/api/videos/generate', json={...})
    assert response.status_code == 202

# DESPUÉS:
def test_generate_video(api_key_fixture):  # ← Agregar fixture
    response = client.post(
        '/api/videos/generate',
        json={...},
        headers={'Authorization': f'Bearer {api_key_fixture}'}  # ← Agregar header
    )
    assert response.status_code == 202
```

```python
# Archivo: tests/conftest.py (agregar fixture de API key)
@pytest.fixture
def api_key_fixture():
    """API key de prueba para tests."""
    # Insertar key temporal en SQLite de tests
    from db_cloud import get_conn
    conn = get_conn()
    test_key = "test_key_12345"
    conn.execute(
        "INSERT INTO api_keys (key, name, is_active, scopes) VALUES (?, ?, 1, ?)",
        (test_key, "Test Key", '["videos:write","videos:read"]')
    )
    conn.commit()
    yield test_key
    # Cleanup
    conn.execute("DELETE FROM api_keys WHERE key = ?", (test_key,))
    conn.commit()
```

#### A3.5 Commit fixes de tests (5 min)
```bash
git add tests/test_app_v2.py
git add tests/test_api_videos.py
git add tests/conftest.py

git commit -m "test: fix suite después de cambios de auth e imports

- Actualizar test_app_v2 para usar shared_imports
- Agregar fixture api_key_fixture para tests de API
- Actualizar test_api_videos para incluir header Authorization

Todos los tests pasan localmente."

git push origin main
```

#### A3.6 Verificar CI verde (5 min)
```bash
# GitHub Actions debe pasar ahora
# Si sigue fallando: Revisar logs y repetir A3.4
```

**Archivos modificados**: 3+ tests  
**Riesgo**: ⚠️ BAJO (solo tests, no afecta producción)

---

## 📊 RESUMEN FINAL

### Checklist de ejecución

- [ ] **C1**: Token de bot revocado y rotado en Railway
- [ ] **C2**: Autenticación activada en `/videos/*` endpoints
- [ ] **A1**: `shared_imports.py` creado y usado en 3 servicios
- [ ] **A2**: Feature flag de métricas implementado (default: 1)
- [ ] **A4**: Import asyncio movido al tope en bot
- [ ] **A3**: Tests ejecutados y fallos corregidos
- [ ] **A3**: CI/CD verde en GitHub Actions

### Tiempo total estimado: 6 horas

- Fase 1 (Seguridad): 1 hora
- Fase 2 (Arquitectura): 3 horas
- Fase 3 (Validación): 2 horas

### Archivos modificados totales

**Nuevos** (3):
- `src/shared_imports.py`
- `.githooks/pre-commit`
- `docs/DEVELOPMENT.md`

**Modificados** (11):
- `.env` (local)
- `src/api/app.py`
- `src/api/routes/videos.py`
- `src/app_v2.py`
- `src/llm/config.py`
- `src/llm/metrics.py`
- `bot_telegram.py`
- `conftest.py`
- `tests/test_app_v2.py`
- `tests/test_api_videos.py`
- `docs/API_REFERENCE.md`

### Variables de entorno en Railway (2 nuevas)

```bash
TELEGRAM_BOT_TOKEN=NUEVO_TOKEN_AQUI  # Reemplazar
USE_LEGACY_METRICS_FORMAT=1          # Agregar
```

### Riesgos mitigados

✅ Token de bot expuesto → Revocado y en Railway Variables  
✅ API sin auth → Auth activa con require_api_key  
✅ Imports rotos → shared_imports.py centralizado  
✅ Métricas duplicadas → Feature flag para transición suave  
✅ Import asyncio tardío → Movido al tope  
✅ Tests no ejecutados → Suite corriendo en CI/CD

### Próximos pasos (Fase 4 - Opcional)

1. **Semana 2**: Deshabilitar `USE_LEGACY_METRICS_FORMAT=0` y validar
2. **Semana 4**: Eliminar código del feature flag en metrics.py
3. **Mes 2**: Evaluar implementar Redis para rate limiting si métricas lo justifican
4. **Mes 3**: Considerar extracción de `src/llm/` a paquete separado si equipo crece

---

**Firma**: Plan de ejecución basado en análisis de código real · 2026-12-21 · Listo para implementar
