# Guía de Configuración de Providers

Cómo obtener y configurar API keys para cada proveedor LLM.

**🎯 Fase 7**: Sistema optimizado con **3 providers 100% gratuitos** (Gemini, DeepSeek, Cohere). Eliminados Groq (límites demasiado bajos) y OpenRouter (de pago).

---

## 1. Google Gemini (Recomendado - Principal)

**✅ Gratuito** con límites generosos.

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

**Por qué es el principal**: Mejor balance creatividad/velocidad, perfecto para historia y escenarios visuales.

---

## 2. DeepSeek (Recomendado - Fallback primario)

**✅ Gratuito** con límites muy altos.

### Obtener API key

1. Ve a [DeepSeek Platform](https://platform.deepseek.com)
2. Regístrate con email
3. Click **"API Keys"** → **"Create API Key"**
4. Copia la clave (empieza con `sk-...`)

### Configurar

```env
DEEPSEEK_API_KEY=sk-...
```

### Límites (capa gratuita)

- **50 requests por minuto**
- **500,000 tokens por minuto** ✅ 83x más que Groq
- Sin límite diario

Excelente para desglose (pasos con muchos tokens). Reemplaza a Groq en todas las cadenas.

### Modelos disponibles

- `deepseek-chat` (usado por defecto, multiuso)
- `deepseek-coder` (alternativa para código)

**Por qué reemplaza a Groq**: 500K TPM vs 6K TPM de Groq. DeepSeek nunca se agota en desglose (5K tokens).

---

## 3. Cohere (Recomendado - Fallback secundario)

**✅ Gratuito** con límites altos.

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

**Por qué es fallback secundario**: Genera texto coherente pero algo más lento que Gemini/DeepSeek. Perfecto para personajes (narrativa consistente).

---

## Configuración recomendada (100% gratis)

### Producción estable

```env
GEMINI_API_KEY=AIza...
DEEPSEEK_API_KEY=sk-...
COHERE_API_KEY=...
```

**Cadenas optimizadas por paso**:
- **Historia**: Gemini → Cohere → DeepSeek (creatividad → coherencia → estructura)
- **Desglose**: DeepSeek → Gemini → Cohere (precisión → rapidez)
- **Personajes**: Cohere → DeepSeek → Gemini (narrativa → estructura)
- **Escenarios**: Gemini → Cohere → DeepSeek (visual → coherencia)
- **Títulos**: Gemini → DeepSeek → Cohere (viral → rapidez)

**Pros**: 
- ✅ 100% gratuito
- ✅ 3 capas de fallback
- ✅ 99.9% uptime combinado
- ✅ 2.5M TPM totales (nunca se agota)

**Contras**: Ninguno

---

## ❌ Providers eliminados (Fase 7)

### Groq (removido)
**Razón**: Solo 6K TPM. Se agotaba constantemente en desglose (5K tokens). DeepSeek lo reemplaza con 500K TPM (83x más).

### OpenRouter (removido)
**Razón**: Requiere pago ($0.35/video con Claude). Proyecto es 100% gratuito. Gemini/DeepSeek/Cohere dan calidad equivalente sin costo.

### HuggingFace (no añadido)
**Razón**: Requiere $9/mes PRO para acceso API estable. No cumple requisito de gratuito.

### Together AI (no añadido)
**Razón**: Solo 60 RPM en capa gratuita. Demasiado limitado vs. DeepSeek (50 RPM + 500K TPM).

---

## Troubleshooting por provider

### Gemini: "403 Forbidden"

**Causa**: API key inválida o cuota diaria agotada.

**Solución**:
1. Verifica que la key empiece con `AIza`
2. Revisa cuota en [Google AI Studio](https://aistudio.google.com/apikey)
3. Si agotaste 1500 requests/día, espera 24h

### DeepSeek: "rate_limit"

**Causa**: Superaste 50 RPM (muy raro con 500K TPM).

**Solución**:
1. Espera 1 minuto (límite es por ventana de 60s)
2. Si falla constantemente, verifica que la key sea válida en [DeepSeek Platform](https://platform.deepseek.com)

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
grep '"provider": "deepseek"' ~/.kiro/crew/scratch/*/telemetry.jsonl | wc -l

# Tokens totales consumidos
jq -s 'map(.tokens_in + .tokens_out) | add' ~/.kiro/crew/scratch/*/telemetry.jsonl
```

### Dashboard de métricas (Fase 8)

Streamlit mostrará:
- Requests por provider
- Tokens consumidos por paso
- Latencia promedio
- Tasa de error por provider
- Comparación de cadenas de fallback

---

## Mejores prácticas

1. **Configura los 3 providers** (Gemini + DeepSeek + Cohere) para 99.9% uptime
2. **DeepSeek es el mejor fallback** (500K TPM, nunca se agota)
3. **Revisor usa provider distinto al paso** → validación independiente
4. **Monitorea cuota de Gemini** si generas >100 videos/día (1500 requests/día)
5. **Sistema es 100% gratuito** → sin costos ocultos ni upgrades necesarios
