# Guía de Configuración de Providers

Cómo obtener y configurar API keys para cada proveedor LLM.

---

## 1. Google Gemini (Recomendado)

**Gratuito** con límites generosos.

### Obtener API key

1. Ve a [Google AI Studio](https://aistudio.google.com/apikey)
2. Inicia sesión con cuenta Google
3. Click **"Get API Key"** → **"Create API key"**
4. Copia la clave (empieza con `AIza...`)

### Configurar

```env
GEMINI_API_KEY=AIzaSy...
```

### Límites (capa gratuita)

- **15 requests por minuto**
- **1 millón de tokens por minuto**
- **1500 requests por día**

Suficiente para ~100 videos/día.

### Modelos disponibles

- `gemini-2.0-flash-exp` (usado por defecto, más rápido)
- `gemini-1.5-pro` (más capaz, más lento)

---

## 2. Groq

**Gratuito** pero con límites muy bajos.

### Obtener API key

1. Ve a [Groq Console](https://console.groq.com/keys)
2. Regístrate con email
3. Click **"Create API Key"**
4. Copia la clave (empieza con `gsk_...`)

### Configurar

```env
GROQ_API_KEY=gsk_...
```

### Límites (capa gratuita)

- **30 requests por minuto**
- **6,000 tokens por minuto** ⚠️ MUY BAJO
- Sin límite diario

El límite de tokens es muy restrictivo. Groq es buen fallback para requests pequeños, pero se agota rápido en desglose (3-5K tokens).

### Modelos disponibles

- `llama-3.3-70b-versatile` (usado por defecto)
- `mixtral-8x7b-32768` (alternativa)

---

## 3. OpenRouter (De pago)

**Premium**: acceso a Claude, GPT-4, y más.

### Obtener API key

1. Ve a [OpenRouter Settings](https://openrouter.ai/settings/keys)
2. Regístrate con email o GitHub
3. Agrega créditos (mínimo $5)
4. Click **"Create Key"**
5. Copia la clave (empieza con `sk-or-v1-...`)

### Configurar

```env
OPENROUTER_API_KEY=sk-or-v1-...
```

### Límites

- **100 requests por minuto**
- **100,000 tokens por minuto**
- Sin límite diario (pagas por uso)

### Modelos disponibles

El sistema usa `anthropic/claude-3.5-sonnet` por defecto, pero puedes cambiar en `src/llm/providers/openrouter.py`:

```python
MODEL = "anthropic/claude-3.5-sonnet"  # Cambiar aquí
# Opciones:
# - "openai/gpt-4-turbo"
# - "anthropic/claude-3-opus"
# - "google/gemini-pro-1.5"
```

### Costos aproximados

| Modelo | Input ($/1M tokens) | Output ($/1M tokens) | Costo por video 60s |
|--------|---------------------|----------------------|---------------------|
| Claude 3.5 Sonnet | $3.00 | $15.00 | ~$0.35 |
| GPT-4 Turbo | $10.00 | $30.00 | ~$0.90 |
| Gemini Pro 1.5 | $1.25 | $5.00 | ~$0.15 |

---

## 4. Cohere

**Gratuito** con límites medios.

### Obtener API key

1. Ve a [Cohere Dashboard](https://dashboard.cohere.com/api-keys)
2. Regístrate con email
3. Click **"Create API Key"** → **"Production"**
4. Copia la clave

### Configurar

```env
COHERE_API_KEY=...
```

### Límites (capa gratuita)

- **10,000 requests por minuto** (muy alto)
- **1 millón de tokens por minuto**
- Sin límite diario

Excelente como último fallback.

### Modelos disponibles

- `command-r-plus` (usado por defecto, más capaz)
- `command-r` (más rápido, menos capaz)

---

## Configuraciones recomendadas

### Desarrollo local (gratis)

```env
GEMINI_API_KEY=AIza...
GROQ_API_KEY=gsk_...
```

Cadena: Gemini → Groq → falla

**Pros**: gratis, cubre 99% casos  
**Contras**: Groq se agota en videos complejos

---

### Producción estable (semi-gratis)

```env
GEMINI_API_KEY=AIza...
GROQ_API_KEY=gsk_...
COHERE_API_KEY=...
```

Cadena: Gemini → Groq → Cohere → falla

**Pros**: gratis, 3 capas de fallback  
**Contras**: Cohere algo más lento que Gemini

---

### Producción premium (pago)

```env
GEMINI_API_KEY=AIza...
OPENROUTER_API_KEY=sk-or-v1-...
COHERE_API_KEY=...
```

Cadena: Gemini → OpenRouter (Claude) → Cohere → falla

**Pros**: máxima calidad con Claude  
**Contras**: ~$0.35 por video

---

## Cambiar orden de fallback

Edita `src/llm/config.py`:

```python
CHAINS = {
    "historia": ["gemini", "openrouter", "cohere"],  # Preferir Claude sobre Groq
    "desglose": ["gemini", "groq", "openrouter"],    # Groq para desglose rápido
    "personajes": ["openrouter", "gemini"],          # Claude mejor para personajes
    "escenarios": ["gemini", "cohere"],              # Sin Groq (muy restrictivo)
    "titulos": ["gemini", "groq", "openrouter"],
}
```

---

## Troubleshooting por provider

### Gemini: "403 Forbidden"

**Causa**: API key inválida o cuota diaria agotada.

**Solución**:
1. Verifica que la key empiece con `AIza`
2. Revisa cuota en [Google AI Studio](https://aistudio.google.com/apikey)
3. Si agotaste 1500 requests/día, espera 24h o paga

### Groq: "rate_limit" cada 2-3 videos

**Causa**: Límite de 6K tokens/min es muy bajo.

**Solución**:
1. No uses Groq para desglose (consume 5K tokens)
2. Quita Groq de la cadena de `desglose`:
   ```python
   "desglose": ["gemini", "openrouter", "cohere"],  # Sin groq
   ```

### OpenRouter: "insufficient_credits"

**Causa**: Sin créditos en la cuenta.

**Solución**:
1. Ve a [OpenRouter Credits](https://openrouter.ai/credits)
2. Agrega $5+ con tarjeta
3. Recarga cada ~15 videos (con Claude)

### Cohere: "invalid_api_key"

**Causa**: Key de Trial en vez de Production.

**Solución**:
1. Genera nueva key tipo **Production** en [Dashboard](https://dashboard.cohere.com/api-keys)
2. Las keys de Trial tienen limitaciones no documentadas

---

## Monitoreo de uso

### Ver consumo en tiempo real

```bash
# Telemetría por provider
grep '"provider": "gemini"' ~/.kiro/crew/scratch/*/telemetry.jsonl | wc -l

# Tokens totales consumidos
jq -s 'map(.tokens_in + .tokens_out) | add' ~/.kiro/crew/scratch/*/telemetry.jsonl
```

### Dashboard de métricas (próximamente)

Streamlit mostrará:
- Requests por provider
- Tokens consumidos por paso
- Latencia promedio
- Tasa de error por provider
- Costo total (si usa OpenRouter)

---

## Mejores prácticas

1. **Siempre configura al menos 2 providers** (ej: Gemini + Groq)
2. **OpenRouter solo para producción** (cuesta dinero)
3. **No uses Groq en pasos grandes** (desglose, escenarios)
4. **Monitorea cuota de Gemini** si generas >50 videos/día
5. **Revisor usa provider distinto** → configura mínimo 2 para independencia
