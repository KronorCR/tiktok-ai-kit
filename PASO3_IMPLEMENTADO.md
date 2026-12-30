# ✅ Paso 3 (Desglose) Implementado

**Fecha:** 2025-01-XX  
**Commit:** `29db47d`  
**Archivos nuevos:** 2 (paso3-desglose.js, paso3-desglose.css)  
**Archivos modificados:** 2 (app.js, backend/routers/historia.py)  
**Líneas totales:** +1020 líneas

---

## 📋 Funcionalidad Implementada

### Backend (`backend/routers/historia.py`)

#### **Endpoint: `POST /api/historia/generar-desglose`**

**Body:**
```json
{
  "proyecto": {
    "session_id": "...",
    "version_elegida": {...},
    "estilo_data": {...},
    "duracion_s": 60,
    "modo": "remake"
  }
}
```

**Response:**
```json
{
  "breakdown": {
    "characters": [
      {
        "id": "char_01",
        "nombre": "Zanahoria",
        "rasgo": "Curioso",
        "rol": "Protagonista",
        "edad_aparente": "Adulto joven"
      }
    ],
    "hooks": [
      {
        "id": "hook_1",
        "categoria": "Pregunta directa",
        "texto_preview": "¿Alguna vez soñaste con...",
        "dialogo": "Narrador: ¿Alguna vez soñaste con..."
      }
    ],
    "selected_hook_id": "hook_1",
    "scenes": [
      {
        "scene_number": 1,
        "title": "Inicio",
        "description": "...",
        "dialogo": "...",
        "duration_sec": 8,
        "characters_involved": ["char_01"],
        "visual_cues": ["primer plano", "fondo cocina"]
      }
    ],
    "duracion_sugerida_s": 65,
    "duracion_motivo": "diálogos y pausas más naturales"
  }
}
```

**Funcionalidad:**
- Llama a `src/pasos_llm.py::generar_desglose_ollama(proyecto)`
- Genera personajes, hooks alternativos, escenas con diálogos
- Calcula duración sugerida vs. objetivo
- Maneja errores con logging detallado

---

### Frontend (`frontend/js/pasos/paso3-desglose.js`)

#### **Clase `Paso3Desglose`**

**Métodos principales:**
- `render()` — Renderizado principal con validación de version_elegida
- `_renderHeader()` — Caption + botón regenerar
- `_generarDesglose()` — Llamada al endpoint con loading state
- `_renderBreakdown()` — Renderiza todo el breakdown
- `_renderSugerenciaDuracion()` — Sugerencia de ajuste (aceptar/mantener)
- `_renderPersonajes()` — Grid 4 columnas con tarjetas de personajes
- `_renderSelectorHook()` — Grid de hooks con preview
- `_renderEscenas()` — Tarjetas de escenas con diálogo/metadatos
- `_seleccionarHook(hook)` — Actualiza selected_hook_id y Escena 1
- `_renderContinuar()` — Botón a Paso 4

**Estados manejados:**
- ✅ **Sin versión elegida:** Muestra advertencia y botón volver a Paso 2
- ⏳ **Generando:** Spinner + mensaje "30-60 segundos"
- ❌ **Error:** Mensaje de error + botón reintentar
- ✅ **Breakdown cargado:** Renderiza personajes, hooks, escenas

**Interacciones:**
- Click en "Elegir" hook → Actualiza diálogo Escena 1
- Click en "Usar Xs y reajustar" → Regenera con nueva duración
- Click en "Mantener Xs" → Marca sugerencia como resuelta
- Click en "🔄 Regenerar" → Limpia breakdown y regenera
- Click en "Continuar a Paso 4" → Navega al siguiente paso

---

### Estilos (`frontend/css/paso3-desglose.css`)

**Componentes estilizados:**

1. **Header**
   - `.desglose-header` — Flex con caption + botón regenerar

2. **Loading**
   - `.loading-desglose` — Contenedor centrado
   - `.spinner` — Animación de rotación (border-top-color accent)
   - `.loading-caption` — Texto secundario

3. **Sugerencia de duración**
   - `.sugerencia-duracion` — Borde izquierdo accent, fondo translúcido
   - `.sugerencia-botones` — Grid 2 columnas (1 col en móvil)

4. **Personajes**
   - `.personajes-grid` — Grid con `grid-template-columns` dinámico
   - `.personaje-card` — Glassmorphism con hover elevation
   - `.chip-rasgo` — Badge amarillo/dorado
   - `.personaje-meta` — Metadatos con `<code>` para IDs

5. **Hooks**
   - `.hooks-grid` — Grid con columnas dinámicas
   - `.hook-card` — Borde sólido, `--elegido` con accent
   - `.hook-preview` — Texto preview con min-height

6. **Escenas**
   - `.escena-card` — Glassmorphism con animación fadeInUp
   - `.escena-header` — Flex con título + badge de duración
   - `.escena-dialogo` — Bloque con borde izquierdo accent
   - `.escena-meta` — Metadatos con borde superior

**Responsive:**
- `@media (max-width: 768px)` — Header column, sugerencia column, hooks 1 col

**Accesibilidad:**
- `@media (prefers-reduced-motion: reduce)` — Desactiva animaciones
- Hover states solo en `@media (hover: hover)`

---

## 🧪 Testing Manual

**Checklist:**

- [ ] **Sin versión elegida:**
  - Ir directamente a Paso 3 sin pasar por Paso 2
  - Debe mostrar advertencia + botón "⬅ Volver al Paso 2"

- [ ] **Generación automática:**
  - Ir a Paso 3 después de elegir versión en Paso 2
  - Debe mostrar spinner "⏳ Generando desglose..."
  - Debe completarse en 30-60 segundos

- [ ] **Sugerencia de duración:**
  - Si LLM sugiere duración diferente, debe mostrar banner azul
  - Click en "✅ Usar Xs y reajustar" → regenera breakdown
  - Click en "Mantener Xs" → oculta sugerencia

- [ ] **Personajes:**
  - Grid de 4 columnas (3 en tablet, 1 en móvil)
  - Cada tarjeta muestra: nombre, chip rasgo, ID, rol, edad
  - Hover debe aplicar elevation (solo en desktop)

- [ ] **Hooks:**
  - Grid con N columnas (una por hook)
  - Hook elegido debe tener borde accent + ✅
  - Click en "Elegir" → actualiza diálogo Escena 1
  - Debe mostrar mensaje "Se actualizó el diálogo de la Escena 1."

- [ ] **Escenas:**
  - Cada tarjeta muestra: número, duración, título, descripción
  - Si hay diálogo, mostrar en bloque resaltado
  - Metadatos: personajes involucrados, visual cues

- [ ] **Regenerar:**
  - Click en "🔄 Regenerar" → limpia y vuelve a generar
  - Debe preservar versión elegida

- [ ] **Error handling:**
  - Si falla generación, mostrar error + botón "🔄 Reintentar"
  - Console debe mostrar detalle del error

- [ ] **Navegación:**
  - Botón "Continuar a Paso 4" debe navegar correctamente
  - Paso debe marcarse como completo en barra de progreso

---

## 🔗 Integración con Backend

**Funciones de `src/` usadas:**

1. **`src/pasos_llm.py::generar_desglose_ollama(proyecto)`**
   - Input: `proyecto` dict con `version_elegida`, `estilo_data`, `duracion_s`, `modo`
   - Output: `breakdown` dict con estructura completa
   - LLM: Usa orquestador unificado (`llm.orchestrator.call`)
   - Cadena: Paso 3 genera personajes, hooks, escenas con `revisar_desglose` step

2. **Schema esperado:**
   - No hay schema Pydantic específico para breakdown (es dict genérico)
   - Campos principales:
     - `characters`: list[dict] con `id`, `nombre`, `rasgo`, `rol`, `edad_aparente`
     - `hooks`: list[dict] con `id`, `categoria`, `texto_preview`, `dialogo`
     - `selected_hook_id`: str
     - `scenes`: list[dict] con `scene_number`, `title`, `description`, `dialogo`, `duration_sec`, `characters_involved`, `visual_cues`
     - `duracion_sugerida_s`: int (opcional)
     - `duracion_motivo`: str (opcional)

3. **Sesión:**
   - `breakdown` se guarda en `proyecto.breakdown` vía `updateSession()`
   - `pasos_completos` se actualiza agregando `'desglose'`
   - `paso_actual` se cambia a `'personajes'` al continuar

---

## 📊 Métricas

| Categoría | Valor |
|-----------|-------|
| Líneas JavaScript | ~600 |
| Líneas CSS | ~400 |
| Endpoints backend | 1 (POST /generar-desglose) |
| Componentes UI | 5 (personajes, hooks, escenas, sugerencia, loading) |
| Estados manejados | 4 (sin versión, loading, error, breakdown cargado) |
| Interacciones | 5 (elegir hook, aceptar/mantener duración, regenerar, continuar) |
| Tiempo generación | 30-60 segundos (típico) |
| Responsive breakpoints | 2 (768px, 640px) |

---

## 🚀 Próximos Pasos

1. **Paso 4 (Personajes):**
   - Generación de fichas completas con imagen de referencia
   - Editor de personajes con prompt de generación
   - Galería de personajes generados

2. **Paso 5 (Escenarios):**
   - Generación de escenarios visuales por escena
   - Editor de escenarios con prompt personalizado

3. **Paso 6 (Animación):**
   - Generación de storyboards animados
   - Preview de animación

4. **Testing E2E:**
   - Playwright tests para flujo completo Paso 0→3
   - Verificar que breakdown se guarda correctamente
   - Validar reintentos automáticos

---

## 📚 Referencias

- **Streamlit original:** `src/ui/pasos_produccion.py::_render_paso_3_desglose()` (línea 336)
- **Backend LLM:** `src/pasos_llm.py::generar_desglose_ollama()` (línea 976)
- **Reglas proyecto:** `.kiro/hooks/AGENTS.md`
- **UX mejoras previas:** `UX_MEJORAS_IMPLEMENTADAS.md` (commit a416814)
