# 🔧 Fixes de Imports para Railway

**Problema:** La API falla al iniciar en Railway con `ModuleNotFoundError`.

**Causa raíz REAL (descubierta tras 4 intentos):**  
API y Streamlit **comparten** `src/llm/` pero tenían `sys.path` diferentes:
- **Streamlit:** `app_v2.py` añade `/app/src` a `sys.path` → ve `llm.*` y `db_cloud`
- **API:** no modificaba `sys.path` → solo veía `src.*`

Intentar usar `from src.llm` en archivos compartidos rompía Streamlit.  
Intentar usar `from llm` en archivos compartidos rompía la API.

**Solución definitiva:** Que **ambos servicios añadan `/app/src` a `sys.path`** al arrancar.

---

## 📋 Resumen de los 5 Fixes Aplicados

### 1. ✅ Fix: Streamlit - `src.db_cloud` → `db_cloud` (REVERTIDO después)
**Commit:** `91cbc0d` → revertido parcialmente en `0e4ad44`  
**Estado:** Ahora ambos usan el mismo criterio

**Contexto inicial (INCORRECTO):**  
Se pensó que Streamlit necesitaba `from db_cloud` y la API `from src.db_cloud`.

**Realidad:**  
Streamlit ya tenía `/app/src` en `sys.path`, así que veía ambos. La API no, así que solo veía `src.*`.

---

### 2. ✅ Fix: API rutas - `llm.metrics` → `src.llm.metrics` (REVERTIDO después)
**Commit:** `2ba2202` → revertido en `0e4ad44`  
**Estado:** Ahora usa `from llm.metrics`

---

### 3. ✅ Fix: Dentro de `src/llm/` - imports absolutos → relativos
**Commit:** `62eed15` ✅ **CORRECTO Y PERMANENTE**

**Contexto:**  
9 archivos en `src/llm/` importaban entre sí con paths absolutos (`from llm.types`), causando `ModuleNotFoundError`.

**Cambios:**
- **9 archivos en `src/llm/`:**
  - `ab_testing.py`
  - `cache_manager.py`
  - `content_generation.py`
  - `metrics.py`
  - `monitoring.py`
  - `rate_limiter.py`
  - `request_handler.py`
  - `suggestion_engine.py`
  - `versioning.py`

- Cambio: `from llm.types import X` → `from .types import X`

**Razón:**  
Dentro de un mismo package (`src/llm/`), los imports entre archivos del mismo nivel deben ser **relativos** (`.types`, `.cache_manager`) para que funcionen independientemente de cómo se importe el package desde fuera.

**Este fix es correcto y no se revierte.**

---

### 4. ❌ Fix INCORRECTO: `src/llm/` - `db_cloud` → `src.db_cloud` (REVERTIDO)
**Commit:** `a7e65c4` → revertido en `0e4ad44`

**Problema:**  
Se cambió `from db_cloud` a `from src.db_cloud` en 3 archivos de `src/llm/`, pero esto rompía Streamlit porque estos archivos son **compartidos** entre API y Streamlit.

**Revertido porque:** la solución correcta es unificar el `sys.path`, no duplicar criterios.

---

### 5. ✅ Fix DEFINITIVO: Unificar `sys.path` en API y Streamlit
**Commit:** `0e4ad44` ✅ **SOLUCIÓN REAL**

**Cambios:**

#### `src/api/app.py`:
```python
def create_app():
    """Factory para crear la app Flask."""
    # Añadir /app/src a sys.path para que db_cloud y llm.* funcionen
    # (mismo comportamiento que Streamlit)
    src_dir = Path(__file__).resolve().parent.parent
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    
    app = Flask(__name__)
    # ...
```

#### `src/api/routes/metrics.py`:
```python
# Antes:
from src.llm.metrics import obtener_metricas_periodo

# Después:
from llm.metrics import obtener_metricas_periodo
```

#### `src/llm/*.py` (3 archivos compartidos):
```python
# Vuelve a:
from db_cloud import get_conn as get_db_connection
```

**Razón:**  
Ahora **ambos servicios ven `/app/src` en su `sys.path`**, así que ambos usan el mismo criterio:
- ✅ `from llm.metrics`
- ✅ `from db_cloud`
- ✅ `from .types` (dentro de `src/llm/`)

---

## 🎯 Estado Final de Imports

### ✅ Criterio UNIFICADO (ambos servicios):

**Gracias a que ambos añaden `/app/src` a `sys.path`:**

#### Archivos en `src/api/` y `src/pages/`:
- ✅ `from llm.metrics import ...` (sin `src.`)
- ✅ `from db_cloud import get_conn` (sin `src.`)
- ✅ `from src.api.middleware import ...` (con `src.` porque están importando su propio package)

#### Archivos en `src/llm/`:
- ✅ Imports entre archivos del mismo package: **relativos** (`from .types`, `from .orchestrator`)
- ✅ Imports externos: **sin `src.`** (`from db_cloud`)

### 📂 Estructura de `sys.path`:

```
sys.path (después de arranque):
├─ /app/src/        ← añadido por app_v2.py (Streamlit) y create_app() (API)
├─ /app/            ← working directory
└─ ...site-packages
```

Ambos ven:
- `llm` → `/app/src/llm/`
- `db_cloud` → `/app/src/db_cloud.py`
- `api` → `/app/src/api/`

---

## 📊 Tabla de Contextos de Ejecución

| Componente | Comando de inicio | Working Dir | `sys.path` incluye | Imports válidos |
|------------|-------------------|-------------|-------------------|-----------------|
| **API Flask** | `gunicorn src.api.app:app`<br>(Railway) | `/app` | `/app/src`<br>(añadido en `create_app()`) | `from llm.metrics`<br>`from db_cloud`<br>`from src.api.middleware` |
| **Streamlit** | `streamlit run src/app_v2.py`<br>(Railway) | `/app` | `/app/src`<br>(añadido en `app_v2.py`) | `from llm.metrics`<br>`from db_cloud` |
| **Dentro de `src/llm/`** | (importado) | - | - | Entre archivos del package:<br>`from .types`<br>`from .orchestrator`<br><br>Externos:<br>`from db_cloud` |

**Clave:** Ambos servicios añaden `/app/src` a `sys.path`, así que usan el mismo criterio de imports.

---

## 🔍 Verificación de Railway

Después del fix definitivo (`0e4ad44`), Railway debería:

1. ✅ **Iniciar la API sin `ModuleNotFoundError`**
2. ✅ **Iniciar Streamlit sin errores** (antes se habría roto con `src.db_cloud`)
3. ⚠️ **Próximos posibles errores (no de imports):**
   - Variables de entorno faltantes (`TURSO_DATABASE_URL`, API keys)
   - Conexión a base de datos
   - Permisos o credenciales
   - Timeouts de workers con LLM calls lentas

**El traceback será DIFERENTE** si falla: ya no será un `ModuleNotFoundError` al inicio, sino un error de runtime o configuración.

---

## 📝 Lecciones Aprendidas

### Regla 1: Imports Relativos vs Absolutos
- **Dentro del mismo package:** usar relativos (`.types`, `.orchestrator`)
- **Desde fuera del package:** depende del `sys.path`

### Regla 2: Código Compartido entre Servicios
Cuando dos servicios (API y Streamlit) comparten código (`src/llm/`):
- ❌ **MAL:** Que cada uno use criterios diferentes (`src.llm` vs `llm`)
- ✅ **BIEN:** Unificar `sys.path` para que ambos usen el mismo criterio

### Regla 3: Modificar `sys.path` al Arranque
- **Streamlit:** ya lo hacía en `app_v2.py`
- **API Flask:** ahora lo hace en `create_app()`
- **Ambos:** añaden `/app/src` antes de los imports

### Regla 4: Verificación Local Correcta
Antes de pushear, probar **con el mismo comando que usa Railway:**

```bash
# Para API (Railway usa gunicorn, no python -m)
cd /ruta/proyecto
env -u PYTHONPATH gunicorn src.api.app:app --bind 127.0.0.1:8080

# Para Streamlit
streamlit run src/app_v2.py
```

**NO** usar `python -m src.api.app`: ejecuta como `__main__`, contexto diferente.

### Regla 5: Archivos Compartidos
Antes de cambiar imports en `src/llm/`, verificar:
```bash
# ¿Quién importa estos archivos?
grep -r "from.*llm\." src/pages/ src/api/
```

Si ambos servicios los usan, el criterio debe ser único.

---

## 🚀 Deploy Actual

**Commit más reciente en master:** `a7e65c4`  
**Estado:** Pusheado a GitHub ✅  
**Railway:** Redesplegando automáticamente (~2 min)

**Próximo paso:** Verificar logs de Railway para confirmar que la API arranca correctamente.

---

## 📂 Archivos Modificados (Total: 15 archivos)

### Commit `91cbc0d` - 3 archivos Streamlit:
- `src/pages/01_📊_Dashboard.py`
- `src/pages/02_💬_Editor_Contenidos.py`
- `src/pages/03_📈_Análisis_AB.py`

### Commit `2ba2202` - 1 archivo API:
- `src/api/routes/metrics.py`

### Commit `62eed15` - 9 archivos llm/:
- `src/llm/ab_testing.py`
- `src/llm/cache_manager.py`
- `src/llm/content_generation.py`
- `src/llm/metrics.py`
- `src/llm/monitoring.py`
- `src/llm/rate_limiter.py`
- `src/llm/request_handler.py`
- `src/llm/suggestion_engine.py`
- `src/llm/versioning.py`

### Commit `a7e65c4` - 3 archivos llm/ (mismo conjunto, diferentes imports):
- `src/llm/metrics.py`
- `src/llm/ab_testing.py`
- `src/llm/suggestion_engine.py`

---

## ✅ Checklist Final

- [x] Imports relativos dentro de `src/llm/`
- [x] Imports absolutos en `src/api/routes/`
- [x] Imports de `db_cloud` con `src.` en archivos usados por la API
- [x] Imports sin `src.` en páginas de Streamlit
- [x] Commits con mensajes descriptivos
- [x] Push a master completado
- [ ] Verificar logs de Railway (pendiente)

---

**Autor:** Kiro AI  
**Fecha:** 2024 (sesión actual)  
**Repositorio:** KronorCR/tiktok-ai-kit
