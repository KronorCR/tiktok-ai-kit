# Guía de Desarrollo - TikTok AI Kit

## Imports de Módulos Compartidos

Todos los servicios deben llamar `setup_imports()` ANTES de importar módulos compartidos:

```python
# ✅ CORRECTO
from shared_imports import setup_imports
setup_imports()

from llm.orchestrator import call
from db_cloud import get_conn

# ❌ INCORRECTO
from llm.orchestrator import call  # ModuleNotFoundError
```

### Módulos que requieren setup:
- `llm.*` (orquestador, providers, tipos)
- `db_cloud` (conexión Turso/SQLite)
- `storage` (Cloudflare R2/filesystem)

### Servicios que ya lo hacen:
- API Flask: `src/api/app.py`
- Streamlit: `src/app_v2.py`
- Tests: `conftest.py`

### ¿Por qué?

El proyecto usa una arquitectura monorepo donde múltiples servicios (API, Streamlit, tests) comparten código en `src/llm/`. Para que los imports funcionen correctamente en todos los contextos, necesitamos asegurar que `src/` esté en `sys.path`.

**Antes** (problemático):
```python
# Cada servicio tenía su propio hack:
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
```

**Ahora** (centralizado):
```python
from shared_imports import setup_imports
setup_imports()  # Idempotente, se puede llamar múltiples veces
```

## Deprecación de Métricas (v1.2.0)

### Feature Flag: USE_LEGACY_METRICS_FORMAT

**Estado actual**: Habilitado por default (`USE_LEGACY_METRICS_FORMAT=1`)

La función `obtener_metricas_periodo()` retorna keys en dos formatos:

**Formato nuevo** (inglés - siempre presente):
```python
{
    'total_requests': 1000,
    'success_rate': 0.95,
    'providers': [  # Array
        {'provider': 'gemini', 'total_requests': 500, ...}
    ],
    'steps': [  # Array
        {'step_name': 'historia', 'total_requests': 300, ...}
    ]
}
```

**Formato legacy** (español - solo si flag=1):
```python
{
    'total_llamadas': 1000,
    'llamadas_exitosas': 950,
    'por_provider': {  # Dict anidado
        'gemini': {'total_llamadas': 500, ...}
    },
    'por_paso': {  # Dict anidado
        'historia': {'total_llamadas': 300, ...}
    }
}
```

### Migración

1. **Actualizar consumers** para usar formato inglés
2. **Deshabilitar flag**: `USE_LEGACY_METRICS_FORMAT=0` en Railway
3. **Validar** durante 2 semanas
4. **Eliminar** código del feature flag en `src/llm/metrics.py`

**Fecha límite**: 2027-01-15 (4 semanas desde implementación)

## Convenciones de Código

### Imports

**Orden recomendado**:
1. Stdlib (os, sys, json)
2. Third-party (streamlit, flask, pydantic)
3. `from shared_imports import setup_imports` + `setup_imports()`
4. Locales relativos (from . import)
5. Locales absolutos (from llm import, from db_cloud import)

### Tipado

- Usar `from __future__ import annotations` en archivos nuevos
- Tipar funciones públicas con Pydantic o `typing`
- Permitir `Any` en casos donde el tipo es dinámico

### Tests

- Ejecutar antes de cada commit: `pytest -q`
- Usar fixtures en `conftest.py` para recursos compartidos
- Nombrar tests: `test_<modulo>_<caso>.py`

## Troubleshooting

### ModuleNotFoundError: No module named 'llm'

**Causa**: Olvidaste llamar `setup_imports()` antes de importar `llm.*`

**Solución**:
```python
from shared_imports import setup_imports
setup_imports()
```

### ImportError: cannot import name 'setup_imports'

**Causa**: `src/` no está en `sys.path` antes de importar `shared_imports`

**Solución** (en archivos de servicios):
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))  # Solo una vez
from shared_imports import setup_imports
```

### DeprecationWarning: Keys de métricas en español

**Causa**: `USE_LEGACY_METRICS_FORMAT=1` activo

**Solución**: Actualizar código para usar keys en inglés:
- `total_llamadas` → `total_requests`
- `por_provider` → `providers` (array)
- `por_paso` → `steps` (array)

## Enlaces

- [Plan de Ejecución Detallado](../PLAN_EJECUCION_DETALLADO.md)
- [Arquitectura del Sistema](./ARCHITECTURE.md)
- [API Reference](./API_REFERENCE.md)
