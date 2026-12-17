# Arquitectura del Sistema

## Flujo completo de generación

```
Usuario ingresa idea/tema
         ↓
┌────────────────────────┐
│ Paso 1: Historia       │  3 versiones → usuario elige una
│ orchestrator.call()    │  Gemini → Groq → OpenRouter → Cohere
└────────────────────────┘
         ↓
┌────────────────────────┐
│ Paso 2: Desglose       │  Beats narrativos + diálogos + timing
│ orchestrator.call()    │  Validación: duración 85-115% objetivo
└────────────────────────┘
         ↓
┌────────────────────────┐
│ Paso 3: Personajes     │  Fichas visuales + anclas de consistencia
│ orchestrator.call()    │  Revisor: coherencia grupal
└────────────────────────┘
         ↓
┌────────────────────────┐
│ Paso 4: Escenarios     │  Iluminación + composición + temperatura
│ orchestrator.call()    │  Uno por escena
└────────────────────────┘
         ↓
┌────────────────────────┐
│ Paso 5: Animación      │  Movimientos de cámara + timing
│ orchestrator.call()    │  Revisor: beats vs timestamps
└────────────────────────┘
         ↓
┌────────────────────────┐
│ Paso 6: Títulos        │  5 opciones → usuario elige
│ orchestrator.call()    │  Optimizados para TikTok
└────────────────────────┘
         ↓
         Video listo para publicar
```

---

## Capas del sistema

### 1. Interface (Streamlit)
- `src/app_v2.py`: UI principal con 8 pasos
- Estado persistente por sesión
- Preview de cada paso antes de continuar

### 2. Orquestador LLM
- `src/llm/orchestrator.py`: punto de entrada único
- Cadena de fallback multi-provider
- Rate limiting + circuit breaker
- Validación automática

### 3. Validadores
- `src/llm/validadores.py`: verifica estructura JSON
- Guards por paso:
  - Historia: 3 versiones, campos requeridos
  - Desglose: duración total vs objetivo ±15%
  - Personajes: IDs únicos, campos visuales completos
  - Escenarios: uno por escena con iluminación

### 4. Revisor independiente
- `src/llm/revisor.py`: evalúa calidad con rúbricas
- Usa provider diferente al generador (cuando posible)
- Score < 3.0 → regenera con hint de mejora

### 5. Providers
- `src/llm/providers/`: wrappers por API
  - `gemini.py`: Google Gemini (preferido)
  - `groq.py`: Groq Llama (fallback rápido)
  - `openrouter.py`: Claude/GPT (fallback premium)
  - `cohere.py`: Cohere (último recurso)

### 6. Pasos de generación
- `src/llm/steps.py`: builders de requests por paso
- Prompts optimizados por idioma (es-419, en)
- Hooks de continuidad para multipart

### 7. Telemetría
- `src/llm/telemetry.py`: registra todas las llamadas
- Formato JSONL para análisis
- Campos: timestamp, provider, tokens, latency, validated

---

## Decisiones de diseño

### ¿Por qué un orquestador centralizado?

Antes cada paso llamaba directamente a un proveedor:
- ❌ Sin fallback: si Groq falla, todo falla
- ❌ Sin rate limiting: se agota cuota rápidamente
- ❌ Validación dispersa: cada paso reimplementa checks
- ❌ Sin telemetría unificada

Ahora con orquestador:
- ✅ Fallback automático entre 4 providers
- ✅ Rate limiting centralizado por proveedor
- ✅ Validación consistente con reintentos
- ✅ Telemetría unificada en un solo lugar

### ¿Por qué revisor independiente?

El revisor usa un proveedor **distinto** al generador para:
- Detectar alucinaciones que el mismo modelo no ve
- Validar coherencia con perspectiva diferente
- Evitar sesgos del modelo generador

Si solo hay un proveedor disponible, el sistema emite WARNING pero continúa.

### ¿Por qué validación en código + revisor?

Dos capas de validación:

1. **Validación en código** (rápida, barata):
   - Estructura JSON correcta
   - Campos requeridos presentes
   - Tipos de datos correctos
   - Rangos numéricos válidos

2. **Revisor LLM** (semántica, cara):
   - Coherencia narrativa
   - Calidad de diálogos
   - Concreción de descripciones
   - Distinción entre versiones

Esto evita llamar al revisor si el JSON básico está mal.

---

## Configuración por entorno

### Desarrollo local
```env
GEMINI_API_KEY=...
GROQ_API_KEY=...
# Sin Turso/R2: todo en SQLite + disco local
```

### Producción multi-usuario
```env
GEMINI_API_KEY=...
GROQ_API_KEY=...
OPENROUTER_API_KEY=...  # Fallback premium
TURSO_DATABASE_URL=...  # BD compartida
TURSO_AUTH_TOKEN=...
R2_ENDPOINT=...         # Archivos en la nube
R2_ACCESS_KEY=...
R2_SECRET_KEY=...
R2_BUCKET=...
```

---

## Performance

### Tiempos promedio por paso

| Paso | Gemini | Groq | Validación | Total |
|------|--------|------|------------|-------|
| Historia (3 versiones) | 8s | 12s | 2s | ~10s |
| Desglose (8 escenas) | 15s | 20s | 3s | ~18s |
| Personajes (3 fichas) | 6s | 8s | 1s | ~7s |
| Escenarios (8) | 12s | 15s | 2s | ~14s |
| Animación | 10s | 14s | 2s | ~12s |
| Títulos (5 opciones) | 4s | 6s | 1s | ~5s |

**Total end-to-end**: ~66 segundos (con Gemini como principal)

### Tokens consumidos (video 60s)

| Paso | Tokens in | Tokens out | Total |
|------|-----------|------------|-------|
| Historia | 1500 | 2000 | 3500 |
| Desglose | 2500 | 3000 | 5500 |
| Personajes | 1800 | 1500 | 3300 |
| Escenarios | 2200 | 2800 | 5000 |
| Animación | 2000 | 2500 | 4500 |
| Títulos | 800 | 400 | 1200 |
| **Total** | **10800** | **12200** | **23000** |

Revisor suma ~30% adicional (~7K tokens).

**Costo por video** (con Gemini gratuito): $0  
**Costo por video** (con OpenRouter Claude): ~$0.35

---

## Tests

### Estructura de tests

```
tests/
├── test_orchestrator.py           # Fallback, rate limiting, timeouts
├── test_orchestrator_bugs.py      # Regresiones específicas
├── test_revisor.py                # Revisor independiente, rúbricas
├── test_pasos_llm_produccion.py   # Presupuesto tiempo, guards
├── test_pasos_llm_fase5.py        # Multipart, guard duración
├── test_ollama_fallback.py        # Ollama local
├── test_app_v2.py                 # UI Streamlit (AppTest)
├── test_golden_*.py               # Golden files de requests/prompts
└── conftest.py                    # Fixtures comunes
```

### Ejecutar suite completa

```bash
pytest -v                     # Todos los tests
pytest tests/test_orchestr*   # Solo orquestador
pytest -k "revisor"           # Solo revisor
pytest --co -q                # Listar tests sin ejecutar
```

726 tests cubriendo:
- Generación de contenido por paso
- Validación de estructura JSON
- Fallback multi-provider
- Rate limiting y timeouts
- Revisor independiente
- Multipart (videos >90s)
- UI Streamlit (AppTest)

---

## Troubleshooting

### Error: "Todos los proveedores fallaron"

**Causa**: Ningún proveedor pudo completar la generación.

**Solución**:
1. Verifica API keys en `.env`
2. Revisa telemetría: `~/.kiro/crew/scratch/<session>/telemetry.jsonl`
3. Busca motivos específicos:
   - `sin API key configurada` → falta clave
   - `rate limit` → espera o cambia provider
   - `validación fallida` → ajusta guards

### Error: "rate limit (retry_after=120s)"

**Causa**: Groq tiene límite muy bajo (6K tokens/min).

**Solución**:
1. Usa Gemini como prioridad (1M tokens/min)
2. Configura OpenRouter para fallback
3. Reduce tamaño de videos (<60s)

### Warning: "juez y generador son el mismo proveedor"

**No es error**. Significa que solo un proveedor está disponible.

**Para mejorar independencia**:
- Configura al menos 2 providers (ej: Gemini + Groq)
- El sistema intentará usar providers distintos automáticamente

### Tests fallan localmente

**Causa común**: Telemetría escribe en disco real.

**Solución**:
```python
# En conftest.py ya está la fixture:
@pytest.fixture
def telemetry_in_tmpdir(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEMETRY_DIR", str(tmp_path / "telemetry"))
    yield tmp_path
```

Usa la fixture en tests que llaman al orquestador.

---

## Roadmap

- [x] Orquestador multi-provider
- [x] Validación automática
- [x] Revisor independiente
- [x] Rate limiting
- [x] Circuit breaker
- [x] Telemetría
- [ ] Dashboard de métricas (Streamlit)
- [ ] A/B testing de prompts
- [ ] Fine-tuning de modelos locales
- [ ] API REST para integración
