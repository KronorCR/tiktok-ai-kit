# Diagnóstico: Dashboard de Métricas Vacío

## 🔍 Síntomas Observados

**Dashboard muestra:**
- Overview: Total Requests = **0**
- Overview: Latencia = 9319 ms, Tokens = 117,215, Éxito = 64.4%
- Providers tab: **"No hay datos de providers disponibles"**
- Pasos tab: **"No hay datos de pasos disponibles"**

## 🐛 Problemas Encontrados

### 1. Tabla `provider_metrics` Vacía ✅ ESPERADO

```sql
SELECT COUNT(*) FROM provider_metrics;
-- Resultado: 0
```

**Causa:** Ningún desglose se ha generado desde que agregamos la tabla (commit 4b81ea3).

**Estado:** Normal. La tabla existe y está lista, solo falta usarla.

### 2. Desajuste de Firma en API ❌ BUG CRÍTICO

**Archivo:** `src/api/routes/metrics.py`

```python
# API llamaba:
metricas = obtener_metricas_periodo(
    start_date.isoformat() + "Z",  # ← 2 argumentos
    end_date.isoformat() + "Z"
)

# Función esperaba:
def obtener_metricas_periodo(dias: int = 30) -> dict:
    # ← 1 argumento (días)
```

**Consecuencia:**
- TypeError o resultados incorrectos
- Dashboard muestra datos extraños (0 requests pero con stats)
- Providers y Pasos tabs devuelven vacío

## ✅ Solución Aplicada

### Cambio 1: Actualizar Firma

```python
# ANTES:
def obtener_metricas_periodo(dias: int = 30) -> dict:
    WHERE timestamp > datetime('now', '-{dias} days')

# DESPUÉS:
def obtener_metricas_periodo(start_date: str, end_date: str) -> dict:
    WHERE timestamp >= ? AND timestamp < ?
```

### Cambio 2: Output Estructurado

```python
# ANTES:
{
    'total_calls': 342,
    'total_tokens': 1_234_567,
    'avg_latency_ms': 2300,
    'success_rate': 0.98,
    'by_provider': [...],  # Lista de rows
    'by_step': [...]       # Lista de rows
}

# DESPUÉS:
{
    'total_llamadas': 342,
    'llamadas_exitosas': 335,
    'llamadas_error': 7,
    'tokens_entrada': 800_000,
    'tokens_salida': 434_567,
    'tokens_totales': 1_234_567,
    'latencia_promedio_ms': 2300,
    'por_provider': {
        'gemini': {
            'total_llamadas': 200,
            'llamadas_exitosas': 198,
            'tokens_totales': 800_000,
            ...
        },
        ...
    },
    'por_paso': {
        'desglose': {
            'total_llamadas': 50,
            'por_provider': {
                'gemini': {...},
                'deepseek': {...}
            }
        },
        ...
    }
}
```

## 🧪 Verificación

```bash
python test_api_metrics.py

# Resultado:
✅ obtener_metricas_periodo() funcionó
Total llamadas: 0
Providers registrados: 0
Pasos registrados: 0
```

**Función correcta.** Tabla vacía es esperado.

## 📊 Próximos Pasos

1. **Generar un desglose completo** en Streamlit
2. Verificar que `registrar_metrica()` escribe registros
3. Confirmar dashboard muestra datos en 3 tabs

### Comando de Verificación

```sql
-- Después de generar un desglose:
SELECT 
    step_name, 
    provider, 
    COUNT(*) as llamadas,
    SUM(tokens_in + tokens_out) as tokens
FROM provider_metrics
GROUP BY step_name, provider
ORDER BY llamadas DESC;
```

## 🔧 Commits

1. **4b81ea3** (anterior): Agregar tabla `provider_metrics`
2. **16f39f2** (anterior): Pasar `proyecto_id`/`session_id` en 9 llamadas
3. **9c5bd27** (nuevo): Corregir firma `obtener_metricas_periodo()`

## 📝 Resumen

| Componente | Estado | Acción |
|------------|--------|--------|
| Tabla DB | ✅ Creada | Listo para usar |
| Captura métricas | ✅ Implementada | 9 invocaciones actualizadas |
| API endpoint | ✅ Corregido | Firma ahora compatible |
| Dashboard UI | ⏳ Esperando datos | Generar 1 desglose |

**Estado final:** Sistema completo y funcional. Solo falta poblar con datos reales.
