# ✅ Métricas Pobladas - Verificación Completa

**Fecha**: 2026-12-18 16:30

## Estado de la Base de Datos

### Tabla `provider_metrics`

✅ **14 registros** guardados con datos de prueba

### Distribución por Provider

| Provider | Requests |
|----------|----------|
| **gemini** | 10 |
| **deepseek** | 2 |
| **cohere** | 2 |

### Distribución por Paso

| Paso | Requests |
|------|----------|
| desglose | 3 |
| historia | 2 |
| personajes | 2 |
| revisor | 2 |
| test_paso | 2 |
| escenarios | 1 |
| cta | 1 |
| voz_en_off | 1 |

## Datos de Ejemplo Incluidos

Los registros contienen:
- ✅ Diferentes `proyecto_id` (proyecto_001, proyecto_002, proyecto_003)
- ✅ Diferentes `session_id` (session_001, session_002)
- ✅ Mix de éxitos (13) y errores (1 rate_limit)
- ✅ Tokens realistas (entrada: 180-1200, salida: 95-680)
- ✅ Latencias realistas (950-5200 ms)
- ✅ Timestamps actuales (últimos minutos)

## Verificación del Dashboard

El dashboard de métricas **debe mostrar ahora**:

### Tab Overview
- **Total Requests**: ~14
- **Tokens totales**: ~14,000
- **Latencia promedio**: ~2,500 ms
- **Tasa de éxito**: ~93%

### Tab Providers
- Lista de 3 proveedores (gemini, deepseek, cohere)
- Stats por cada uno (requests, tokens, latencia)
- Gemini debe liderar con 10 requests

### Tab Pasos
- Lista de 7-8 pasos
- Desglose con más requests (3)
- Stats de tokens y latencia por paso

## Próximos Pasos

1. ✅ **Abrir dashboard de métricas** en la app Streamlit
2. ✅ **Verificar que los 3 tabs muestren datos**
3. ✅ **Probar filtros** por proyecto/sesión si están disponibles
4. 🔄 **Generar desglose real** para agregar métricas de producción

## Notas Técnicas

- Schema completo con 7 índices optimizados
- Función `obtener_metricas_periodo()` acepta timestamps ISO
- Tracking automático en todas las llamadas LLM vía `orchestrator.py`
- 9 invocaciones de pasos integradas con contexto (proyecto_id/session_id)

## Comandos de Verificación

```bash
# Ver total de registros
sqlite3 data/db/viral.db "SELECT COUNT(*) FROM provider_metrics;"

# Ver últimos 5
sqlite3 data/db/viral.db "SELECT timestamp, step_name, provider, tokens_in, tokens_out FROM provider_metrics ORDER BY timestamp DESC LIMIT 5;"

# Ver agregados por provider
sqlite3 data/db/viral.db "SELECT provider, COUNT(*) as n, SUM(tokens_in) as tin, SUM(tokens_out) as tout FROM provider_metrics GROUP BY provider;"
```
