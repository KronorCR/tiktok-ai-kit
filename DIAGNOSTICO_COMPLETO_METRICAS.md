# 🔍 Diagnóstico Completo: Error Dashboard Métricas

**Fecha**: 2026-12-18 16:35  
**Error reportado**: `obtener_metricas_periodo() got an unexpected keyword argument 'dias'`

---

## 🎯 Problema Principal

El dashboard de métricas (`src/pages/2_📊_Métricas.py`) no podía cargar datos porque había **desajustes de firma y formato** entre la función `obtener_metricas_periodo()` y la UI.

---

## 🔎 Análisis por Capas

### 1. **Desajuste de Firma** ❌

| Componente | Firma Esperada | Firma Real |
|------------|---------------|------------|
| **UI (Métricas.py)** | `obtener_metricas_periodo(dias=30)` | ❌ Firma antigua |
| **Función (metrics.py)** | `obtener_metricas_periodo(start_date, end_date)` | ✅ Firma nueva (ISO) |

**Causa**: La función fue actualizada en commit `9c5bd27` para aceptar timestamps ISO (requerido por el API), pero la UI no fue actualizada al mismo tiempo.

**Síntoma**: `TypeError: got an unexpected keyword argument 'dias'`

---

### 2. **Desajuste de Keys** ❌

La función devolvía keys en español, pero la UI esperaba keys en inglés:

| Key Esperada (UI) | Key Devuelta (Función) | Estado |
|-------------------|----------------------|--------|
| `total_requests` | `total_llamadas` | ❌ No coincide |
| `success_rate` | _(no devuelta)_ | ❌ Faltante |
| `avg_latency_ms` | `latencia_promedio_ms` | ❌ No coincide |
| `total_tokens` | `tokens_totales` | ❌ No coincide |
| `providers` (array) | `por_provider` (dict) | ❌ Formato diferente |
| `steps` (array) | `por_paso` (dict) | ❌ Formato diferente |
| `timeline` (array) | _(no devuelta)_ | ❌ Faltante |

**Causa**: La función fue diseñada originalmente para el API interno (keys en español, formato dict) pero la UI fue creada esperando un formato diferente (keys en inglés, formato array).

**Síntoma**: Dashboard mostraba "No hay datos" aunque la tabla tenía 14 registros.

---

### 3. **Formato de Datos** ❌

**Problema con `providers` y `steps`:**

```python
# Función devolvía (dict):
{
  'por_provider': {
    'gemini': {'total_llamadas': 10, ...},
    'deepseek': {'total_llamadas': 2, ...}
  }
}

# UI esperaba (array):
{
  'providers': [
    {'provider': 'gemini', 'total_requests': 10, ...},
    {'provider': 'deepseek', 'total_requests': 2, ...}
  ]
}
```

pandas `DataFrame()` necesita un array de dicts, no un dict anidado.

---

## ✅ Soluciones Aplicadas

### Fix 1: Actualizar Llamada en UI

**Archivo**: `src/pages/2_📊_Métricas.py` línea 65

```python
# ANTES ❌
metrics = obtener_metricas_periodo(dias=periodo)

# DESPUÉS ✅
end_date = datetime.now()
start_date = end_date - timedelta(days=periodo)

metrics = obtener_metricas_periodo(
    start_date=start_date.isoformat(),
    end_date=end_date.isoformat()
)
```

---

### Fix 2: Reescribir Return de la Función

**Archivo**: `src/llm/metrics.py` línea 195

Ahora la función devuelve **ambos formatos** para mantener backward compatibility:

```python
return {
    # Formato para UI (inglés, arrays)
    'total_requests': total_calls,
    'success_rate': success_rate,
    'avg_latency_ms': avg_latency,
    'total_tokens': total_tokens,
    'providers': providers_array,  # Array para pandas
    'steps': steps_array,          # Array para pandas
    
    # Formato para API (español, dicts) - backward compat
    'total_llamadas': total_calls,
    'llamadas_exitosas': success_calls,
    'por_provider': por_provider,  # Dict original
    'por_paso': por_paso,          # Dict original
    # ...
}
```

---

## 📊 Resultado Esperado

Con estos fixes, el dashboard ahora debe mostrar:

### Tab Overview ✅
- Total Requests: **14**
- Latencia Promedio: **~2,500 ms**
- Tasa de Éxito: **~93%**
- Tokens Totales: **~14,000**

### Tab Providers ✅
Tabla con 3 filas:
- gemini: 10 requests
- deepseek: 2 requests
- cohere: 2 requests

Gráficas de latencia y tasa de error.

### Tab Pasos ✅
Tabla con 7-8 filas (historia, desglose, personajes, etc.)
Gráfica de pastel de distribución.

### Tabs A/B Tests y Sugerencias ✅
Funcionales (no dependen de métricas).

---

## 🧪 Verificación

Para verificar el fix:

```bash
# 1. Verificar que hay datos en DB
cd C:\ProyectoTikTok
.\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, 'src'); from db_cloud import get_conn; print(f'Total registros: {get_conn().execute(\"SELECT COUNT(*) FROM provider_metrics\").fetchone()[0]}')"

# 2. Iniciar app Streamlit
streamlit run src/app_v2.py

# 3. Navegar a página "📊 Métricas" en el sidebar

# 4. Seleccionar período "Últimos 30 días"

# 5. Verificar que los 3 tabs muestran datos
```

---

## 📝 Commits Relacionados

1. `16f39f2`: Contexto en registrar_metrica (proyecto_id/session_id)
2. `4b81ea3`: Schema DB + migración
3. `0ea5c60`: Docs implementación
4. `9c5bd27`: **Fix firma ISO** ← cambió la firma pero no actualizó UI
5. `eefd2f3`: Docs diagnóstico dashboard vacío
6. `e605571`: Docs métricas pobladas
7. _(pending)_: **Fix completo UI + formato**

---

## 🎓 Lecciones Aprendidas

1. ✅ **Coherencia de interfaces**: Cuando cambias la firma de una función pública, actualiza TODOS sus call sites en el mismo commit
2. ✅ **Testing end-to-end**: Un test unitario de `obtener_metricas_periodo()` pasaba, pero el flujo completo UI→función fallaba
3. ✅ **Backward compatibility**: Devolver ambos formatos (antiguo + nuevo) evita romper integraciones existentes
4. ✅ **Naming conventions**: Elegir inglés o español para keys y mantenerlo consistente en toda la capa
5. ✅ **Data shapes**: pandas espera arrays de dicts, no dicts anidados

---

## 🔄 Próximos Pasos

1. ✅ Commitear fix completo
2. ⏳ Iniciar app y verificar dashboard funciona
3. ⏳ Generar desglose REAL (no de prueba) para métricas de producción
4. ⏳ Agregar timeline (requests por día) para gráfica temporal
5. ⏳ Considerar agregar filtros por proyecto/sesión en UI
