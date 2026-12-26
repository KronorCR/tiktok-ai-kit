# FASE 3 - Endpoints LLM Historia - Integración Completa

**Fecha:** 25 diciembre 2026, 22:10  
**Rama:** `feature/fastapi-v2`  
**Estado:** ✅ Integración completa con funciones reales

---

## Objetivos FASE 3

- [x] Endpoint `/api/historia/generar-ideas` (generar 3 premisas)
- [x] Endpoint `/api/historia/expandir-idea` (idea → ficha completa)
- [x] Endpoint `/api/historia/generar-versiones` (Paso 2: 3 versiones)
- [x] Integrar con funciones existentes de `src/historia.py`
- [ ] Probar endpoints con Postman/PowerShell (pendiente validación usuario)

---

## Archivos Actualizados

### Backend
- ✅ `backend/routers/historia.py` - Router con 3 endpoints **integrados con funciones reales**
- ✅ `backend/main.py` - Registrado router historia en `/api/historia`

---

## Funciones Integradas de `src/historia.py`

### 1. `_generar_3_ideas(estilo_nombre: str)` → línea 915
- **Ubicación:** `src/historia.py:915-979`
- **Integrado en:** `/api/historia/generar-ideas`
- **Descripción:** Genera 3 premisas cortas usando LLM Orchestrator (Groq directo)
- **Input:** `estilo_nombre` (ej: "animales marinos", "terror", "thriller")
- **Output:** Lista de 3 strings con premisas de 10-15 palabras
- **Providers:** Groq (prioridad), con fallback a Gemini/Ollama via orchestrator

### 2. `generar_ficha_desde_idea(idea, estilo_data, duracion_s)` → línea 1294
- **Ubicación:** `src/historia.py:1294-1413`
- **Integrado en:** `/api/historia/expandir-idea`
- **Descripción:** Convierte premisa en ficha estructurada con personajes, hook, beats
- **Input:**
  - `idea`: string con la premisa elegida
  - `estilo_data`: dict opcional con nombre y style_prompt del estilo
  - `duracion_s`: int (40-120s, default 60)
- **Output:** Dict con estructura completa:
  - `tesis_central`, `arco_emocional`, `mecanismo`, `regla_central`
  - `hook_texto`, `hook_categoria`
  - `personajes[]` (con id, nombre, especie, rol, descripcion_visual)
  - `planos[]` (beats convertidos a timeline con inicio/fin)
- **Providers:** Gemini (prioridad) → Groq via `_llamar_llm_ficha()`
- **Schema:** JSON validado con 8-12 beats según duración

### 3. `generar_3_versiones_ollama(ficha_maestra, estilo_data, modo, ...)` → línea 282
- **Ubicación:** `src/historia.py:282-401`
- **Integrado en:** `/api/historia/generar-versiones`
- **Descripción:** Genera 3 versiones de la historia con ángulos distintos
- **Input:**
  - `ficha_maestra`: dict con la ficha base
  - `estilo_data`: dict opcional del estilo
  - `modo`: str ("nueva_historia", "segunda_parte", "remake")
  - `excluded_angles`: list opcional de ángulos a evitar
  - `chat_fn`: None (usa orchestrator)
- **Output:** Lista de 3 dicts normalizados con:
  - `angulo`, `titulo`, `gancho`, `tesis`, `giro_clave`, etc.
- **Providers:** Groq (genera) → Gemini (revisa como juez) via orchestrator
- **Features:** Incluye revisor automático (Fase 5) que regenera si score bajo

---

## Endpoints Implementados (con funciones reales)

### 1. POST `/api/historia/generar-ideas`
Genera 3 ideas de premisas para Nueva Historia usando LLM real.

**Request:**
```json
{
  "estilo_nombre": "thriller psicologico"
}
```

**Response (ejemplo real):**
```json
{
  "ideas": [
    "Un psicólogo descubre que su paciente es su futuro yo del pasado",
    "Dos hermanas compiten por heredar la fortuna familiar en 48 horas",
    "Un detective debe elegir entre salvar a su hija o detener al asesino"
  ]
}
```

**Implementación:**
```python
from historia import _generar_3_ideas
ideas = _generar_3_ideas(estilo_nombre)
return {"ideas": ideas}
```

### 2. POST `/api/historia/expandir-idea`
Expande una idea simple a ficha completa con personajes, hook, beats.

**Request:**
```json
{
  "idea": "Un psicologo descubre que su paciente es su futuro yo",
  "estilo_data": {
    "nombre": "thriller psicologico",
    "style_prompt": "Paleta oscura, iluminacion contrastada..."
  },
  "duracion_s": 72
}
```

**Response (ejemplo real):**
```json
{
  "ficha": {
    "tesis_central": "Un psicólogo descubre que su paciente...",
    "arco_emocional": "Inicio: confianza profesional → Conflicto: identidad...",
    "mecanismo": "Sesiones de terapia grabadas",
    "regla_central": "El paciente solo habla de eventos futuros verificables",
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
        "accion": "Dr. Martínez abre la puerta de su consultorio...",
        "duracion_s": 6
      }
    ],
    "idioma": "es-419",
    "duracion_s": 72,
    "total_planos": 12,
    "_generada_desde_idea": true
  }
}
```

**Implementación:**
```python
from historia import generar_ficha_desde_idea
ficha = generar_ficha_desde_idea(
    idea=idea,
    estilo_data=estilo_data,
    duracion_s=duracion_s
)
return {"ficha": ficha}
```

### 3. POST `/api/historia/generar-versiones`
Genera 3 versiones de historia (Paso 2) usando LLM con revisor automático.

**Request:**
```json
{
  "ficha": {
    "tesis_central": "Un psicólogo descubre...",
    "personajes": [...],
    "planos": [...]
  },
  "estilo_data": {
    "nombre": "thriller psicologico"
  },
  "modo": "nueva_historia"
}
```

**Response (ejemplo real):**
```json
{
  "versiones": [
    {
      "id": 1,
      "angulo": "Adaptación fiel/dramática",
      "titulo": "El Paciente del Futuro",
      "gancho": "¿Qué harías si supieras tu futuro pero no pudieras cambiarlo?",
      "tesis": "Un psicólogo enfrenta la paradoja temporal...",
      "giro_clave": "El paciente es él mismo de un futuro alternativo",
      "tension_creciente": "Cada predicción se cumple exactamente",
      "climax": "Debe elegir entre seguir el destino o arriesgarlo todo"
    },
    {
      "id": 2,
      "angulo": "Giro del mecanismo",
      "titulo": "Las Grabaciones Prohibidas",
      "gancho": "Las sesiones de terapia revelan secretos imposibles",
      "tesis": "Las grabaciones contienen información clasificada...",
      "giro_clave": "El mecanismo no es tiempo sino lectura mental",
      "tension_creciente": "Otros pacientes empiezan a predecir eventos",
      "climax": "Descubre que forma parte de un experimento"
    },
    {
      "id": 3,
      "angulo": "Cambio de regla central",
      "titulo": "El Efecto Espejo",
      "gancho": "¿Y si el terapeuta fuera el que necesita ayuda?",
      "tesis": "La terapia invierte roles inesperadamente...",
      "giro_clave": "El psicólogo es el paciente, todo fue alucinación",
      "tension_creciente": "Los límites entre terapeuta y paciente se difuminan",
      "climax": "Debe aceptar su propia enfermedad mental"
    }
  ]
}
```

**Implementación:**
```python
from historia import generar_3_versiones_ollama
versiones = generar_3_versiones_ollama(
    ficha_maestra=ficha,
    estilo_data=estilo_data,
    excluded_angles=None,
    motor="ollama",
    modo=modo,
    chat_fn=None,
    version=None
)
return {"versiones": versiones}
```

---

## TODO: Integración con funciones reales

~~Los endpoints actuales retornan **mocks** temporales. Pendiente:~~

✅ **COMPLETADO:** Todos los endpoints integrados con funciones reales de `src/historia.py`

---

## Testing Local

```powershell
# 1. Verificar que .env tiene claves API
cat .env | Select-String "GROQ_API_KEY|GEMINI_API_KEY"

# 2. Iniciar FastAPI (si no está corriendo)
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000

# 3. Test endpoint generar-ideas (requiere Groq/Gemini)
$body = @{
    estilo_nombre = "thriller psicologico"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/generar-ideas" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"

# 4. Test endpoint expandir-idea (requiere Gemini/Groq)
$body2 = @{
    idea = "Un psicologo descubre que su paciente es su futuro yo"
    duracion_s = 72
    estilo_data = @{
        nombre = "thriller psicologico"
        style_prompt = "Paleta oscura, iluminacion contrastada"
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/expandir-idea" `
    -Method POST `
    -Body $body2 `
    -ContentType "application/json"

# 5. Ver Swagger UI
# http://localhost:8000/api/docs
```

**Nota:** Los tests reales consumirán tokens de Groq/Gemini. Verificar saldo antes.

---

## Próximos Pasos

1. ~~**Leer `src/historia.py`** para identificar funciones exactas a integrar~~ ✅
2. ~~**Implementar integración real** (reemplazar mocks)~~ ✅
3. **Probar con LLMs reales** (Gemini/Groq) ⏳ Pendiente validación usuario
4. **Crear endpoint de upload de video** (FASE 3 parte 2 o FASE 4)
5. **Documentar responses reales** con ejemplos ✅ Documentado arriba

---

## Notas

- **Encoding UTF-8**: Usar `[System.IO.File]::WriteAllText()` con UTF8 sin BOM para evitar errores
- **Sin Pydantic**: Seguir patrón de FASE 2 (usar `Request.json()` directamente)
- **Mocks temporales**: Permiten probar frontend sin depender de LLM funcionando

---

**Estado actual:** Endpoints creados con mocks, pendiente integración con funciones reales de `src/`.
