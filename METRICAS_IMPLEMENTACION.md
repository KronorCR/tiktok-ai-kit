# Implementación de Sistema de Métricas LLM

## 📊 Overview

Sistema completo de tracking de métricas para todas las llamadas a proveedores LLM (Gemini, DeepSeek, Cohere), con persistencia en base de datos y visualización en dashboard.

## ✅ Componentes Implementados

### 1. Base de Datos

**Tabla: `provider_metrics`**

Ubicación: `src/db_schema.sql`, migración en `migrations/add_provider_metrics.sql`

Columnas:
- `id` (INTEGER PK): ID autoincremental
- `timestamp` (TEXT): ISO-8601 UTC timestamp
- `step_name` (TEXT): Nombre del paso (historia, desglose, personajes, etc.)
- `provider` (TEXT): Proveedor usado (gemini, deepseek, cohere)
- `model` (TEXT): Modelo específico (gemini-2.0-flash-exp, etc.)
- `tokens_in` (INTEGER): Tokens de entrada
- `tokens_out` (INTEGER): Tokens de salida
- `latency_ms` (INTEGER): Latencia en milisegundos
- `success` (INTEGER): 1=éxito, 0=error
- `error_type` (TEXT): Tipo de error si falló (rate_limit, auth_error, timeout, etc.)
- `proyecto_id` (TEXT): FK a proyectos.run_id - **CLAVE para filtrado**
- `session_id` (TEXT): Session ID de Streamlit - **CLAVE para filtrado**

Índices optimizados (7):
- `idx_metrics_timestamp`: Para filtrado por fecha
- `idx_metrics_provider`: Para agregación por proveedor
- `idx_metrics_step`: Para agregación por paso
- `idx_metrics_proyecto`: Para filtrar por proyecto
- `idx_metrics_session`: Para filtrar por sesión
- `idx_metrics_success`: Para cálculo de error rate
- `idx_metrics_composite`: Para queries combinadas (timestamp+provider+step)

### 2. Captura de Métricas

**Archivo: `src/llm/metrics.py`**

#### `registrar_metrica()`
Registra automáticamente cada llamada LLM:
```python
registrar_metrica(
    step_name="desglose",
    provider="gemini", 
    response=llm_response,  # LLMResponse o None
    success=True,
    error_type=None,
    proyecto_id=proyecto["run_id"],
    session_id=st.session_state.get("session_id")
)
```

**Integrado en**: `src/llm/orchestrator.py`
- Cada llamada a `_orch.call()` registra métricas automáticamente
- Captura éxitos y errores
- No falla la llamada principal si falla el registro

### 3. Orquestador Actualizado

**Archivo: `src/llm/orchestrator.py`**

Cambios:
1. **Firma actualizada** de `call()`:
   ```python
   def call(
       step_name: str,
       messages: list,
       schema: Optional[dict] = None,
       # ... otros params ...
       proyecto_id: Optional[str] = None,  # ← NUEVO
       session_id: Optional[str] = None    # ← NUEVO
   ) -> LLMResponse:
   ```

2. **8 registros de métricas** añadidos:
   - En éxito (con response)
   - En cada tipo de error (sin response)
   - Captura error_type apropiado

3. **Función auxiliar** `reset_breaker()`:
   - Para resetear circuit breakers entre reintentos
   - Usado en desglose multipart

### 4. Integración en Pasos LLM

**Archivo: `src/pasos_llm.py`**

**9 invocaciones actualizadas** con contexto:
1. `paso_historia()` - línea ~186
2. `paso_desglose()` - líneas 448, 547 (dos llamadas)
3. `paso_escenas()` - línea ~765
4. `paso_personajes()` - línea ~871
5. `paso_revisor()` - líneas ~1019, ~1080 (dos llamadas)
6. `paso_cta()` - línea ~1230
7. `paso_voz_en_off()` - línea ~1363

Todas ahora pasan:
```python
response = _orch.call(
    # ... params existentes ...
    proyecto_id=proyecto["run_id"],
    session_id=st.session_state.get("session_id")
)
```

### 5. API de Consulta

**Función: `obtener_metricas_periodo(dias=30)`**

Retorna:
```python
{
    'total_calls': 342,
    'total_tokens': 1_234_567,
    'avg_latency_ms': 2300,
    'success_rate': 0.98,
    'by_provider': [
        {
            'provider': 'gemini',
            'calls': 200,
            'tokens': 800_000,
            'avg_latency_ms': 2100,
            'success_rate': 0.99,
            'errors': 2
        },
        # ...
    ],
    'by_step': [
        {
            'step_name': 'desglose',
            'calls': 50,
            'tokens': 300_000,
            'avg_latency_ms': 3200,
            'most_used_provider': 'gemini'
        },
        # ...
    ],
    'by_day': [
        {'day': '2025-01-19', 'calls': 45, 'tokens': 123_456},
        # ...
    ]
}
```

## 🔧 Aplicación de Migración

Para bases de datos existentes:

```bash
# Opción 1: SQL directo
sqlite3 data/db/viral.db < migrations/add_provider_metrics.sql

# Opción 2: Script Python (si sqlite3 CLI no disponible)
python -c "
import sqlite3
sql = open('migrations/add_provider_metrics.sql').read()
conn = sqlite3.connect('data/db/viral.db')
conn.executescript(sql)
conn.commit()
print('✅ Migración aplicada')
"
```

## 📈 Dashboard Integration

El dashboard de métricas (presumiblemente en `src/ui/dashboard_metricas.py` o similar) debe:

1. **Importar**:
   ```python
   from llm.metrics import obtener_metricas_periodo
   ```

2. **Llamar** con período deseado:
   ```python
   metricas = obtener_metricas_periodo(dias=30)
   ```

3. **Mostrar**:
   - **Overview tab**: `total_calls`, `total_tokens`, `avg_latency_ms`, `success_rate`
   - **Providers tab**: Iterar `by_provider`, mostrar por proveedor
   - **Pasos tab**: Iterar `by_step`, mostrar por paso
   - **Tendencias**: Graficar `by_day`

## 🧪 Verificación

Script de test incluido verificó:
- ✅ Esquema correcto (12 columnas)
- ✅ Escritura funcional (`registrar_metrica()`)
- ✅ Lectura funcional (`obtener_metricas_periodo()`)

Para verificar en producción:
1. Generar un desglose completo
2. Verificar registros en `provider_metrics`:
   ```sql
   SELECT * FROM provider_metrics ORDER BY timestamp DESC LIMIT 10;
   ```
3. Comprobar dashboard muestra datos en tabs vacíos anteriormente

## 📝 Commits

1. **16f39f2**: "feat(metrics): implementar captura completa de métricas en todas las llamadas LLM"
   - Orquestador actualizado
   - Pasos_llm actualizado con 9 invocaciones
   
2. **4b81ea3**: "feat(metrics): agregar tabla provider_metrics para tracking de llamadas LLM"
   - Schema DB actualizado
   - Migración creada
   - Scripts de utilidad incluidos

## 🎯 Resultado Esperado

**ANTES** (problema reportado):
- Overview: 0 requests pero mostraba latency/tokens
- Providers tab: vacío
- Pasos tab: vacío

**DESPUÉS** (con esta implementación):
- Overview: Muestra total correcto de llamadas + métricas agregadas
- Providers tab: Lista todos los proveedores con sus stats
- Pasos tab: Lista todos los pasos con sus stats
- Todo filtrable por `proyecto_id` y `session_id`

## 🚀 Próximos Pasos

1. **Verificar dashboard** lee y muestra las métricas correctamente
2. **Agregar filtros** por proyecto/sesión en UI si no existen
3. **Considerar métricas adicionales**:
   - Costo estimado por provider (tokens × precio/1M)
   - P50/P95/P99 de latencias
   - Tasa de degradación (fallback a providers secundarios)

## 🔒 Notas de Implementación

- **Backward compatible**: `proyecto_id` y `session_id` son opcionales
- **Fail-safe**: Error en registro de métricas no afecta llamada principal
- **Performance**: Índices optimizados para queries del dashboard
- **Dual-mode**: Funciona con Turso (cloud) y SQLite local
- **Robusto**: 714+ tests existentes preservados
