# Arquitectura del Orquestador LLM

El orquestador (`src/llm/orchestrator.py`) maneja todas las llamadas a LLMs con fallback automático, rate limiting y validación.

---

## Flujo de llamada

```
Paso solicita generación
       ↓
orchestrator.call(step_name, request)
       ↓
Cadena de fallback: Gemini → Groq → OpenRouter → Cohere
       ↓
Validación del JSON
       ↓
Revisor independiente (otro provider)
       ↓
Respuesta final o regeneración con hint
```

---

## Providers soportados

| Provider | Modelo | Uso | Rate Limits |
|----------|--------|-----|-------------|
| **Gemini** | `gemini-2.0-flash-exp` | Generación principal | 15 RPM, 1M TPM |
| **Groq** | `llama-3.3-70b-versatile` | Fallback rápido | 30 RPM, 6K TPM |
| **OpenRouter** | `anthropic/claude-3.5-sonnet` | Fallback premium | 100 RPM, 100K TPM |
| **Cohere** | `command-r-plus` | Último fallback | 10K RPM, 1M TPM |

Configuración en `src/llm/config.py`:
- `CHAINS`: orden de fallback por paso
- `RATE_LIMITS`: límites por provider
- `PROVIDER_TIMEOUT_S`: timeout por llamada

---

## Cadenas de fallback por paso

```python
CHAINS = {
    "historia": ["gemini", "openrouter", "cohere"],
    "desglose": ["gemini", "groq", "openrouter"],
    "personajes": ["gemini", "groq"],
    "escenarios": ["gemini", "openrouter", "cohere"],
    "titulos": ["gemini", "groq", "openrouter"],
}
```

Cada paso intenta los providers en orden hasta obtener una respuesta válida.

---

## Presupuesto de tiempo

Cada paso tiene **180 segundos** máximo (`PASO_PRESUPUESTO_S`).

El orquestador:
1. Verifica tiempo restante antes de cada intento
2. Salta un provider si su timeout no cabe en el tiempo restante
3. Registra el motivo cuando se agota el presupuesto

Ejemplo:
```
Paso "desglose" inicia con 180s
  - Gemini (timeout 60s): falla tras 15s → quedan 165s
  - Groq (timeout 45s): intenta → éxito en 8s
Total usado: 23s de 180s
```

---

## Rate limiting

Cada provider tiene dos límites:

1. **Tokens por minuto** (TPM): suma de tokens in + out en ventana de 60s
2. **Requests por minuto** (RPM): número de llamadas en ventana de 60s

Antes de cada llamada, `_respetar_presupuesto()`:
- Cuenta tokens/requests en la ventana móvil
- Bloquea la llamada si se supera el límite
- Devuelve `(False, motivo)` para saltar al siguiente provider

---

## Circuit breaker

Si un provider falla con error de autenticación o cuota agotada:
1. Se marca como "abierto" por 300 segundos
2. Se salta automáticamente en llamadas posteriores
3. Se reintenta después del timeout

Implementación:
```python
_BREAKER_STATE = {}  # {provider: timestamp_opened}
_BREAKER_TIMEOUT_S = 300

def _breaker_is_open(provider_name: str) -> bool:
    if provider_name not in _BREAKER_STATE:
        return False
    elapsed = time.monotonic() - _BREAKER_STATE[provider_name]
    return elapsed < _BREAKER_TIMEOUT_S
```

---

## Validación de respuestas

Después de cada generación exitosa, el orquestador valida:

1. **Estructura JSON**: coincide con el schema esperado
2. **Campos requeridos**: todos presentes y no vacíos
3. **Duración total**: suma de escenas vs objetivo ±15%
4. **IDs únicos**: sin duplicados en personajes/escenas
5. **Coherencia**: personajes mencionados existen en la lista

Si falla, reintenta con un hint del error (máximo 3 intentos por provider).

Código: `src/llm/validadores.py`

---

## Revisor independiente

Después de generar contenido, el revisor (`src/llm/revisor.py`):
1. Recibe el JSON generado + nombre del provider generador
2. Llama al orquestador con la misma cadena
3. **Detecta** si el juez es el mismo provider que el generador
4. Emite **WARNING** si coinciden (pierde independencia)
5. Evalúa el contenido con rúbricas específicas por paso

Rúbricas en `_RUBRICAS`:
- **historia**: coherencia con tesis, concreción, distinción, longitud, gancho
- **desglose**: tempo, beats narrativos, diálogos, continuidad
- **escenarios**: iluminación, composición, temperatura emocional

Score promedio < 3.0 → rechaza y devuelve instrucción para regenerar.

---

## Telemetría

Cada llamada registra en `~/.kiro/crew/scratch/<session>/telemetry.jsonl`:

```json
{
  "timestamp": "2026-12-17T17:30:00",
  "step_name": "desglose",
  "provider": "gemini",
  "model": "gemini-2.0-flash-exp",
  "tokens_in": 2048,
  "tokens_out": 1536,
  "latency_ms": 8234,
  "validated": true,
  "degraded": false,
  "attempts": 1
}
```

En tests, telemetría se redirige a `tmp_path` con fixture `telemetry_in_tmpdir`.

---

## Manejo de errores

El orquestador captura y clasifica errores:

| Error | Acción | Reintenta |
|-------|--------|-----------|
| `AuthError` | Abre circuit breaker | No, pasa al siguiente |
| `QuotaExhaustedError` | Abre circuit breaker | No |
| `RateLimitError` | Espera `retry_after_s` | Sí (si <20s) |
| `TimeoutError` | Espera exponencial | Sí (máx 3) |
| `InvalidOutputError` | Regenera con hint | Sí (máx 3) |
| `AllProvidersFailedError` | Propaga al flujo | No |

Si toda la cadena falla, lanza `AllProvidersFailedError` con lista de motivos.

---

## Ejemplo de uso

```python
from llm import orchestrator
from llm.steps import build_historia_request

# Construir request
request = build_historia_request(
    modo="nueva_historia",
    estilo_data={"nombre": "Fruta Disney"},
    idioma="es-419"
)

# Llamar orquestador
try:
    response = orchestrator.call(
        step_name="historia",
        request=request,
        ficha={}
    )
    print(f"Provider: {response.provider}")
    print(f"Versiones: {response.parsed_json}")
except AllProvidersFailedError as e:
    print(f"Falló: {e.reasons}")
```

---

## Configuración de API keys

Variables de entorno requeridas (al menos una):

```env
GEMINI_API_KEY=AIza...
GROQ_API_KEY=gsk_...
OPENROUTER_API_KEY=sk-or-v1-...
COHERE_API_KEY=...
```

El orquestador salta automáticamente providers sin clave configurada.

---

## Tests

Suite completa en:
- `tests/test_orchestrator.py`: cadena de fallback, rate limiting, timeouts
- `tests/test_orchestrator_bugs.py`: casos edge y regresiones
- `tests/test_revisor.py`: revisor independiente y rúbricas
- `tests/test_pasos_llm_produccion.py`: presupuesto de tiempo, guards

Ejecutar:
```bash
pytest tests/test_orchestrator*.py -v
```

---

## Troubleshooting

**"No se pudo completar 'historia'. Todos los proveedores fallaron"**
- Verifica que al menos una API key esté configurada
- Revisa logs en telemetry.jsonl para ver motivos específicos
- Aumenta `PASO_PRESUPUESTO_S` si el timeout es muy corto

**"rate limit (retry_after=120s, muy largo)"**
- Groq tiene límite de 6K tokens/min (muy bajo)
- Usa Gemini como prioridad o aumenta `_MAX_RETRY_WAIT_S`

**"juez y generador son el mismo proveedor"**
- Normal si solo un provider está disponible
- No afecta funcionalidad, solo independencia de revisión
- Configura más providers para mejorar diversidad
