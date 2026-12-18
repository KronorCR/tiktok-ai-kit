# Sistema de Métricas y A/B Testing - Fase 8

## Overview

El sistema captura automáticamente cada llamada LLM y almacena:
- Provider usado (gemini, deepseek, cohere)
- Tokens consumidos (entrada + salida)
- Latencia (ms)
- Éxito/error (con tipo de error)
- Paso LLM (historia, desglose, personajes, etc.)

## Acceso al Dashboard

El dashboard está integrado como **página múltiple de Streamlit**:

### En Railway / Producción

1. Abre tu app: `https://tu-app.railway.app`
2. Menú lateral → **📊 Métricas**
3. Listo!

### Local

```bash
# Opción 1: Desde app principal (recomendado)
streamlit run app_v2.py
# Luego: menú lateral → 📊 Métricas

# Opción 2: Dashboard standalone
streamlit run pages/2_📊_Métricas.py
```

**Ventajas**:
- ✅ Mismo puerto (funciona en Railway)
- ✅ No requiere configuración extra
- ✅ Sesión compartida

## Configuración de Base de Datos

### Opción 1: SQLite Local (desarrollo)

```bash
# El schema se aplica automáticamente en la primera ejecución
# No requiere configuración adicional
```

### Opción 2: Turso (producción)

```bash
# 1. Crear base de datos en Turso
turso db create tiktok-ai-kit-metrics

# 2. Obtener URL y token
turso db show tiktok-ai-kit-metrics
turso db tokens create tiktok-ai-kit-metrics

# 3. Configurar variables de entorno
export TURSO_DATABASE_URL="libsql://[tu-db].turso.io"
export TURSO_AUTH_TOKEN="[tu-token]"

# 4. Aplicar schema
turso db shell tiktok-ai-kit-metrics < sql/metrics_schema.sql
```

En Railway, configurar estas variables en el panel de Variables de Entorno.

## Pestañas del Dashboard

### 1. 📈 Overview

Resumen general de métricas:
- **Total Llamadas**: Número de llamadas LLM realizadas
- **Tokens Totales**: Suma de tokens consumidos
- **Latencia Promedio**: Tiempo medio de respuesta
- **Tasa de Éxito**: % de llamadas exitosas

**Gráficos:**
- Actividad diaria (últimos 7/30/90 días)
- Distribución de uso por provider

### 2. 🤖 Providers

Análisis detallado por proveedor:
- Tabla de métricas (llamadas, tokens, latencia, éxito, errores)
- Gráfico de latencia promedio por provider
- Gráfico de tasa de error por provider

**Métricas clave:**
- Success Rate: % de llamadas exitosas
- Avg Latency: Tiempo promedio de respuesta
- Errors: Número de fallos

### 3. 🔧 Pasos

Métricas agrupadas por paso LLM:
- Expandir cada paso para ver detalles
- Comparar cadena configurada vs provider más usado
- Detectar si fallback se está usando frecuentemente

**Información por paso:**
- Cadena configurada en `llm/config.py`
- Provider más usado en la práctica
- Tokens y latencia promedio

### 4. ⚖️ Tests A/B

Framework para comparar dos cadenas de fallback:

**Crear Test:**
1. Nombre del test (descriptivo)
2. Paso a evaluar (historia, desglose, etc.)
3. Cadena A (ej: `['gemini', 'cohere']`)
4. Cadena B (ej: `['deepseek', 'gemini']`)
5. Prompt de prueba (mismo para ambas)
6. Número de runs por cadena (3-10)

**Determinación de Ganador:**
1. **Success Rate**: Si una cadena tiene <50% éxito, pierde
2. **Latencia**: Si diferencia >500ms, gana la más rápida
3. **Tokens**: En caso de empate, gana la que usa menos tokens

**Ejemplo de Uso:**

```python
from llm.ab_testing import crear_test_ab, ejecutar_test_ab
from llm.types import LLMRequest

# Crear test
test_id = crear_test_ab(
    test_name="Historia: Gemini vs DeepSeek primario",
    step_name="historia",
    chain_a=["gemini", "cohere", "deepseek"],
    chain_b=["deepseek", "gemini", "cohere"],
    prompt="Genera una historia de suspenso de 60 segundos...",
    num_runs=5
)

# Ejecutar test
result = ejecutar_test_ab(
    test_id=test_id,
    request=LLMRequest(
        system="Eres un guionista experto...",
        prompt="Genera una historia...",
        json_schema=HISTORIA_SCHEMA,
        temperature=0.7
    )
)

print(f"Ganador: {result['winner']}")
print(result['reasoning'])
```

### 5. 💡 Sugerencias

Motor híbrido de optimización (reglas automáticas + análisis LLM):

#### Reglas Automáticas (Built-in)

1. **Reordenar cadena**: Si fallback se usa >70%, mover a primario
2. **Error rate alto**: Si provider falla >15%, mover al final
3. **Latencia alta**: Si provider es >2x más lento que promedio
4. **Tokens excesivos**: Si paso usa >5K tokens/llamada
5. **Fallback innecesario**: Si primario >98% éxito, simplificar cadena

#### Análisis LLM

Se activa cuando:
- Hay alertas críticas (high priority)
- Cambió la configuración de CHAINS
- Pasaron 7 días desde el último análisis
- Usuario hace clic en "🧠 Análisis Profundo con IA"

**El LLM detecta:**
- Patrones complejos (ej: "desglose falla con gemini solo cuando tokens_in >4K")
- Optimizaciones no obvias (ej: "títulos no necesita fallback")
- Anomalías temporales (ej: "cohere lento los lunes")

#### Sistema de Feedback

Cada sugerencia tiene 3 botones:
- **✅ Aplicar**: Registra que se aplicó (mejora confianza de reglas aprendidas)
- **❌ Rechazar**: Descarta la sugerencia
- **👍 Útil**: Marca como útil sin aplicar

**Aprendizaje Continuo:**
1. LLM identifica patrones en sus sugerencias
2. Sistema extrae reglas candidatas
3. Tras 3+ aplicaciones con mejora >80%, se activan automáticamente
4. Reglas aprendidas aparecen junto a las built-in

## Schema de Base de Datos

Ver: `sql/metrics_schema.sql`

**Tablas principales:**
- `provider_metrics`: Cada llamada LLM (timestamp, step, provider, tokens, latencia, success)
- `ab_tests`: Tests A/B (chains, prompt, ganador, métricas)
- `suggestion_rules`: Reglas aprendidas (condición, acción, confianza)
- `llm_suggestions`: Historial de análisis LLM
- `suggestion_feedback`: Feedback del usuario

## Uso Programático

### Captura de Métricas

```python
from llm.metrics import registrar_metrica, obtener_metricas_periodo

# Captura automática (ya integrada en orchestrator.py)
registrar_metrica(
    step_name="historia",
    provider="gemini",
    response=response,  # LLMResponse
    success=True
)

# Obtener métricas agregadas
metrics = obtener_metricas_periodo(dias=30)
print(f"Total llamadas: {metrics['total_calls']}")
print(f"Success rate: {metrics['success_rate']:.1%}")
```

### Motor de Sugerencias

```python
from llm.suggestion_engine import SuggestionEngine

engine = SuggestionEngine()

# Generar sugerencias
suggestions = engine.generar_sugerencias(metrics)

for s in suggestions:
    print(f"[{s.priority}] {s.text}")
    print(f"  Razón: {s.reasoning}")
    print(f"  Impacto: {s.impact}")
    if s.code_change:
        print(f"  Código: {s.code_change}")

# Registrar feedback
engine.registrar_feedback(
    suggestion_id=s.id,
    rule_id=s.rule_id,
    action='applied',
    result_metrics=obtener_metricas_periodo(7)
)
```

## Ejemplo: Optimización de CHAINS

**Situación inicial:**
```python
CHAINS = {
    "historia": ["gemini", "cohere", "deepseek"],
    "desglose": ["gemini", "deepseek"],
}
```

**Dashboard detecta:**
- Historia: DeepSeek usado 85% del tiempo (fallback frecuente)
- Desglose: Gemini 2500ms, DeepSeek 1200ms

**Sugerencias:**
1. 🔴 "Reordenar cadena de 'historia'" (DeepSeek 85% vs gemini 15%)
2. 🟡 "DeepSeek más rápido en 'desglose'" (1200ms vs 2500ms)

**Configuración optimizada:**
```python
CHAINS = {
    "historia": ["deepseek", "gemini", "cohere"],  # DeepSeek primario
    "desglose": ["deepseek", "gemini"],            # DeepSeek primario
}
```

**Resultado:**
- Latencia historia: -800ms promedio
- Latencia desglose: -1300ms promedio
- Uso de fallback: 15% → 5%

## Troubleshooting

### "No hay métricas registradas"

**Causa**: La tabla `provider_metrics` está vacía.

**Solución**:
1. Verificar que el schema SQL fue aplicado
2. Generar videos para capturar métricas
3. Verificar logs de orchestrator.py

### "Error cargando métricas: no such table"

**Causa**: Schema no aplicado.

**Solución (SQLite local)**:
```python
from db_cloud import get_conn
db = get_conn()
# Ejecutar SQL de sql/metrics_schema.sql manualmente
```

**Solución (Turso)**:
```bash
turso db shell <tu-db> < sql/metrics_schema.sql
```

### "Análisis LLM falla con AllProvidersFailedError"

**Causa**: No hay providers disponibles o todos sin cuota.

**Solución**:
1. Verificar API keys en `.env`
2. Revisar cuotas de DeepSeek/Gemini/Cohere
3. El análisis LLM es opcional, las reglas automáticas funcionan sin él

## Roadmap

- [ ] **Fase 8A** (completada): Captura + Dashboard + Sugerencias básicas + A/B testing
- [ ] **Fase 8B** (futuro): Extracción automática de patrones LLM → reglas
- [ ] **Fase 8C** (futuro): Auto-tune: aplicar sugerencias automáticamente en staging
- [ ] **Fase 8D** (futuro): Multi-workspace: métricas agregadas por usuario/organización

## Referencias

- Código fuente: `src/llm/metrics.py`, `src/llm/suggestion_engine.py`, `src/llm/ab_testing.py`
- Tests: `tests/test_metrics.py`, `tests/test_suggestion_engine.py`, `tests/test_ab_testing.py`
- Dashboard: `src/dashboard_metrics.py`
- Schema: `sql/metrics_schema.sql`
