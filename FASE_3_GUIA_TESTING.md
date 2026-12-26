# 🧪 FASE 3 - Guía de Testing Local

Guía paso a paso para probar los 3 endpoints de historia con APIs reales (Groq/Gemini).

---

## 📋 Pre-requisitos

### 1. Configurar Claves API en `.env`

Abre el archivo `.env` en la raíz del proyecto y agrega (si no existen):

```env
# APIs LLM
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxx

# Opcional (si tienes Ollama local)
OLLAMA_BASE_URL=http://localhost:11434
```

**Obtener claves:**
- **Groq:** https://console.groq.com/keys (gratis, 30 req/min)
- **Gemini:** https://aistudio.google.com/app/apikey (gratis, 15 req/min)

### 2. Verificar que las claves están configuradas

```powershell
# En PowerShell, desde c:\ProyectoTikTok
Get-Content .env | Select-String "GROQ_API_KEY|GEMINI_API_KEY"

# Deberías ver algo como:
# GROQ_API_KEY=gsk_***
# GEMINI_API_KEY=AIzaSy***
```

---

## 🚀 Paso 1: Iniciar FastAPI

```powershell
# En c:\ProyectoTikTok (asegúrate de estar en rama feature/fastapi-v2)
git branch  # Debe mostrar * feature/fastapi-v2

# Iniciar servidor FastAPI
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000

# Deberías ver:
# INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
# INFO:     Started reloader process [XXXXX] using WatchFiles
```

**Dejar esta ventana abierta** (el servidor queda corriendo).

Abre **otra ventana de PowerShell** para los siguientes pasos.

---

## 🧪 Paso 2: Probar Endpoint 1 - Generar Ideas (Rápido)

**Tiempo:** ~2-5 segundos  
**Consumo:** 200-500 tokens (~$0.001 USD)  
**Provider:** Groq (rápido)

### Opción A: PowerShell

```powershell
# En OTRA ventana PowerShell (la primera tiene el servidor corriendo)
cd c:\ProyectoTikTok

$body = @{
    estilo_nombre = "thriller psicologico"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/generar-ideas" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"
```

### Respuesta Esperada

```json
{
  "ideas": [
    "Un psicólogo descubre que su paciente es su futuro yo del pasado",
    "Dos hermanas compiten por heredar la fortuna familiar en 48 horas",
    "Un detective debe elegir entre salvar a su hija o detener al asesino"
  ]
}
```

### Posibles Errores

**Error 1: HTTP 500 - "No se pudieron generar ideas"**
- **Causa:** Groq API key inválida o sin créditos
- **Solución:** Verificar clave en `.env`, revisar logs del servidor FastAPI

**Error 2: "Connection refused"**
- **Causa:** FastAPI no está corriendo
- **Solución:** Verificar que el servidor esté activo en la primera ventana

**Error 3: ImportError / ModuleNotFoundError**
- **Causa:** Faltan imports en `src/historia.py`
- **Solución:** Revisar logs del servidor, puede necesitar agregar `sys.path`

---

## 🧪 Paso 3: Probar Endpoint 2 - Expandir Idea (Lento)

**Tiempo:** ~5-10 segundos  
**Consumo:** 800-1500 tokens (~$0.003 USD)  
**Provider:** Gemini (JSON schema grande)

```powershell
$body2 = @{
    idea = "Un psicologo descubre que su paciente es su futuro yo"
    duracion_s = 72
    estilo_data = @{
        nombre = "thriller psicologico"
        style_prompt = "Paleta oscura, iluminacion contrastada, ambiente tenso"
    }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/expandir-idea" `
    -Method POST `
    -Body $body2 `
    -ContentType "application/json"
```

### Respuesta Esperada (Fragmento)

```json
{
  "ficha": {
    "tesis_central": "Un psicólogo descubre que su paciente...",
    "arco_emocional": "Inicio: confianza profesional → Conflicto: identidad...",
    "hook_texto": "Mi paciente predijo mi divorcio hace tres meses",
    "hook_categoria": "conflicto",
    "personajes": [
      {
        "id": "P1",
        "nombre": "Dr. Martínez",
        "especie": "humano",
        "rol": "protagonista",
        "descripcion_visual": "Hombre de 45 años, traje formal..."
      }
    ],
    "planos": [
      {
        "orden": 1,
        "inicio": 0.0,
        "fin": 6.0,
        "accion": "Dr. Martínez abre la puerta...",
        "duracion_s": 6
      }
    ],
    "total_planos": 12,
    "duracion_s": 72
  }
}
```

---

## 🧪 Paso 4: Probar Endpoint 3 - Generar Versiones (Muy Lento)

**Tiempo:** ~15-30 segundos  
**Consumo:** 2000-3000 tokens (~$0.01 USD)  
**Provider:** Groq (genera) + Gemini (revisa)

**NOTA:** Este endpoint requiere una **ficha completa** del Paso 2. Si el Paso 2 funcionó, puedes usar su respuesta aquí.

```powershell
# Primero, guardar la ficha del paso anterior en una variable
$fichaCompleta = (Invoke-RestMethod -Uri "http://localhost:8000/api/historia/expandir-idea" -Method POST -Body $body2 -ContentType "application/json").ficha

# Ahora generar versiones
$body3 = @{
    ficha = $fichaCompleta
    estilo_data = @{
        nombre = "thriller psicologico"
    }
    modo = "nueva_historia"
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/generar-versiones" `
    -Method POST `
    -Body $body3 `
    -ContentType "application/json"
```

### Respuesta Esperada (Fragmento)

```json
{
  "versiones": [
    {
      "id": 1,
      "angulo": "Adaptación fiel/dramática",
      "titulo": "El Paciente del Futuro",
      "gancho": "¿Qué harías si supieras tu futuro pero no pudieras cambiarlo?",
      "giro_clave": "El paciente es él mismo de un futuro alternativo"
    },
    {
      "id": 2,
      "angulo": "Giro del mecanismo",
      "titulo": "Las Grabaciones Prohibidas"
    },
    {
      "id": 3,
      "angulo": "Cambio de regla central",
      "titulo": "El Efecto Espejo"
    }
  ]
}
```

---

## 🌐 Paso 5: Probar con Swagger UI (Interfaz Visual)

Más fácil que PowerShell, especialmente para ver la estructura JSON.

1. **Abrir navegador:** http://localhost:8000/api/docs
2. **Expandir** `POST /api/historia/generar-ideas`
3. **Click** en "Try it out"
4. **Editar JSON:**
   ```json
   {
     "estilo_nombre": "ciencia ficcion"
   }
   ```
5. **Click** en "Execute"
6. **Ver respuesta** abajo en "Response body"

**Repetir** para los otros 2 endpoints.

---

## 📊 Monitoreo Durante Testing

### Ver Logs del Servidor

En la ventana donde corre FastAPI, verás logs como:

```
INFO:     127.0.0.1:XXXXX - "POST /api/historia/generar-ideas HTTP/1.1" 200 OK
INFO:llm.orchestrator:Llamando provider: groq
INFO:llm.orchestrator:Respuesta exitosa de groq (450 tokens, 3.2s)
```

### Errores Comunes

**"Provider groq failed: API key invalid"**
→ Clave Groq incorrecta en `.env`

**"All providers failed"**
→ Groq Y Gemini fallaron. Revisar conexión internet + claves

**"JSON parsing error"**
→ LLM retornó texto que no es JSON válido (raro con Gemini/Groq)

---

## ✅ Criterios de Éxito

Marca cada uno al completarlo:

- [ ] **Paso 2.1**: `/generar-ideas` retorna 3 strings de premisas (no "zanahoria espía")
- [ ] **Paso 2.2**: Latencia < 10 segundos
- [ ] **Paso 2.3**: Ideas tienen sentido narrativo (personaje + conflicto)

- [ ] **Paso 3.1**: `/expandir-idea` retorna ficha con `personajes[]` y `planos[]`
- [ ] **Paso 3.2**: `total_planos` ≥ 10 (para 72s)
- [ ] **Paso 3.3**: `hook_texto` es frase corta coherente (no placeholder)
- [ ] **Paso 3.4**: Personajes tienen `especie` y `descripcion_visual`

- [ ] **Paso 4.1**: `/generar-versiones` retorna 3 versiones distintas
- [ ] **Paso 4.2**: Cada versión tiene `angulo`, `titulo`, `gancho` diferentes
- [ ] **Paso 4.3**: Latencia < 40 segundos (incluye revisor Gemini)

---

## 🐛 Troubleshooting

### Problema 1: "ModuleNotFoundError: No module named 'historia'"

**Causa:** `sys.path` no incluye `src/`

**Solución:**
```python
# Verificar en backend/routers/historia.py línea 10
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))
```

### Problema 2: "AttributeError: module 'historia' has no attribute '_generar_3_ideas'"

**Causa:** Función es privada (empieza con `_`), Python puede no exportarla

**Solución:** Verificar que `src/historia.py` tiene la función en línea 915:
```powershell
Get-Content src\historia.py | Select-String "def _generar_3_ideas" -Context 0,2
```

### Problema 3: Timeout / Proceso cuelga

**Causa:** LLM tarda mucho (Gemini gratis tiene rate limits)

**Solución:** Esperar 30-60s. Si persiste, cancelar (Ctrl+C) y reintentar.

---

## 🎯 Siguiente: Integración con Frontend

Una vez que los 3 endpoints funcionan:

1. **Crear componentes JavaScript** (`frontend/js/pasos/paso1-ideas.js`)
2. **Consumir endpoints** con `fetch()` o `api.js`
3. **Mostrar loading states** (spinner 5-30s)
4. **Renderizar resultados** (tarjetas de ideas, ficha, versiones)

Ver **FASE 4** en `PLAN_MIGRACION_FASTAPI.md` para detalles.

---

## 📝 Reporte de Testing

Al finalizar, crea un archivo `FASE_3_TESTING_RESULTADO.md` con:

```markdown
# Resultado Testing FASE 3

**Fecha:** [hoy]
**Endpoints probados:** 3/3

## Resultados

### Endpoint 1: /generar-ideas
- ✅/✗ Funcionó
- Latencia: X segundos
- Notas: [cualquier observación]

### Endpoint 2: /expandir-idea
- ✅/✗ Funcionó
- Latencia: X segundos
- Notas: [ejemplo de ficha generada]

### Endpoint 3: /generar-versiones
- ✅/✗ Funcionó
- Latencia: X segundos
- Notas: [ángulos generados]

## Problemas Encontrados
[Ninguno / lista de errores]

## ✅ Validación Usuario
FASE 3 está: [✅ OK / ✗ Requiere ajustes]
```

---

**Estado:** Guía completa. Listo para testing.
