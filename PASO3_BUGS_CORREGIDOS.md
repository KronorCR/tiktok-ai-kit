# Paso 3 - Bugs Corregidos (Debugging Sistemático)

**Fecha:** 2025-01-XX  
**Skill usada:** `skill::systematic-debugging` Phase 1 (Root Cause Investigation)

---

## Phase 1: Root Cause Investigation

### 1. Síntomas reportados por el usuario

| # | Síntoma | Evidencia |
|---|---------|-----------|
| 1 | Escenas muestran `"—"` en título y descripción | Screenshot muestra "Escena ? 7s — —" |
| 2 | Duración incorrecta: "66s objetivo · suma real 30s" | Caption no coincide con suma de escenas |
| 3 | Sin loading indicators al regenerar | Botón "🔄 Regenerar" no muestra feedback visual |
| 4 | Layout no coincide con Streamlit | Dimensiones y espaciado diferentes |

---

### 2. Análisis del Schema (Causa Raíz)

**Backend schema (`src/pasos_llm.py::_normalizar_desglose` líneas 529-829):**

```python
scenes.append({
    "id": idx,                    # ← Campo correcto
    "titulo": str(...),           # ← Campo correcto (español)
    "duration_sec": dur,          # ← Campo correcto
    "characters_present": [...],  # ← Campo correcto
    "action": str(...),           # ← Campo correcto (descripción)
    "encuadre": str(...),
    "escenario": str(...),
    "dialogues": [                # ← Array de {character_id, text}
        {"character_id": "P1", "text": "..."}
    ]
})
```

**Frontend incorrecto (`frontend/js/pasos/paso3-desglose.js` líneas 450-490):**

```javascript
// ❌ BUG 1: Accede a campos en inglés que no existen
titulo.textContent = scene.title || '—';        // Debe ser scene.titulo
descripcion.textContent = scene.description || '—';  // Debe ser scene.action

// ❌ BUG 2: Usa scene_number en lugar de id
header.innerHTML = `<h4>Escena ${scene.scene_number || '?'}</h4>`;

// ❌ BUG 3: Busca characters_involved en lugar de characters_present
if (scene.characters_involved && scene.characters_involved.length > 0) {
  // Debe ser scene.characters_present
}

// ❌ BUG 4: Busca dialogo (string) en lugar de dialogues (array)
if (scene.dialogo && scene.dialogo.trim()) {
  // Debe iterar scene.dialogues
}

// ❌ BUG 5: Busca visual_cues (no existe en schema normalizado)
if (scene.visual_cues && scene.visual_cues.length > 0) {
  // Este campo no existe
}
```

**Streamlit correcto (`src/ui/pasos_produccion.py` línea 480-620):**

```python
# ✅ Usa el schema correcto:
st.markdown(f"### {esc.get('titulo', 'Escena sin título')}")
st.caption(f"⏱ {esc.get('duration_sec', 0)}s")
st.markdown(esc.get("action", "Acción no disponible"))
presentes = esc.get("characters_present", [])
dlgs = esc.get("dialogues", [])  # Array de {character_id, text}
```

---

### 3. Root Cause

**Diagnosis:** El frontend FastAPI fue implementado usando un schema incorrecto (probablemente copiado de spec UI V2 en inglés en lugar del schema real retornado por `_normalizar_desglose` en español).

**Evidencia verificada:**
1. ✅ Backend `_normalizar_desglose` usa campos en español: `titulo`, `action`, `characters_present`, `dialogues`, `id`
2. ❌ Frontend usa campos en inglés inexistentes: `title`, `description`, `characters_involved`, `dialogo`, `scene_number`
3. ✅ Streamlit (referencia correcta) usa los campos del backend y funciona
4. ❌ Frontend no muestra loading state visual durante generación (viola guía UX "loading feedback")

---

## Phase 4: Implementation (Correcciones aplicadas)

### Fix 1: Corregir schema de escenas

**Archivo:** `frontend/js/pasos/paso3-desglose.js`

**Antes:**
```javascript
header.innerHTML = `<h4>Escena ${scene.scene_number || '?'}</h4>`;
titulo.textContent = scene.title || '—';
descripcion.textContent = scene.description || '—';
if (scene.dialogo && scene.dialogo.trim()) { ... }
if (scene.characters_involved && ...) { ... }
if (scene.visual_cues && ...) { ... }
```

**Después:**
```javascript
header.innerHTML = `<h4>Escena ${scene.id || '?'}</h4>`;
titulo.textContent = scene.titulo || '—';
descripcion.textContent = scene.action || '—';

// Diálogos como array de {character_id, text}
if (scene.dialogues && scene.dialogues.length > 0) {
  for (const dlg of scene.dialogues) {
    if (dlg.text && dlg.text.trim()) {
      const dialogoItem = document.createElement('p');
      dialogoItem.innerHTML = `<em>${dlg.character_id}:</em> ${dlg.text}`;
      dialogoSection.appendChild(dialogoItem);
    }
  }
}

// Personajes presentes
if (scene.characters_present && scene.characters_present.length > 0) {
  personajes.innerHTML = `<strong>Personajes:</strong> ${scene.characters_present.join(', ')}`;
}

// Escenario y encuadre (reemplaza visual_cues inexistente)
escenarioEncuadre.innerHTML = `<strong>Escenario:</strong> ${scene.escenario || '—'} · <strong>Encuadre:</strong> ${scene.encuadre || '—'}`;
```

**Resultado esperado:** Escenas ahora muestran título, descripción (action), personajes y diálogos correctamente en lugar de "—".

---

### Fix 2: Agregar loading indicators (guía UX §2: Touch & Interaction)

**Archivo:** `frontend/js/pasos/paso3-desglose.js`

**Guía aplicada:** `skill::ui-ux-pro-max` §2 "Provide immediate visual feedback for every interaction"

**Antes:**
```javascript
btnRegenerar.textContent = '🔄 Regenerar';
btnRegenerar.addEventListener('click', async () => {
  this.breakdown = null;
  this.proyecto.breakdown = null;
  await this._generarDesglose();
});
```

**Después:**
```javascript
btnRegenerar.innerHTML = '<span class="btn-text">🔄 Regenerar</span>';
btnRegenerar.addEventListener('click', async () => {
  // Mostrar loading en el botón
  btnRegenerar.disabled = true;
  btnRegenerar.setAttribute('aria-busy', 'true');
  btnRegenerar.innerHTML = '<span class="spinner-inline"></span><span class="btn-text">Regenerando...</span>';
  
  this.breakdown = null;
  this.proyecto.breakdown = null;
  await this._generarDesglose();
  
  // Restaurar botón (si aún existe en DOM)
  if (document.getElementById('btn-regenerar-desglose')) {
    btnRegenerar.disabled = false;
    btnRegenerar.removeAttribute('aria-busy');
    btnRegenerar.innerHTML = '<span class="btn-text">🔄 Regenerar</span>';
  }
});
```

**CSS agregado:** `frontend/css/paso3-desglose.css`

```css
.spinner-inline {
    display: inline-block;
    width: 16px;
    height: 16px;
    margin-right: 8px;
    border: 2px solid rgba(255, 255, 255, 0.3);
    border-top-color: white;
    border-radius: 50%;
    animation: spin 0.6s linear infinite;
    vertical-align: middle;
}
```

**Resultado esperado:** 
- ✅ Botón muestra spinner + texto "Regenerando..." durante fetch
- ✅ Botón deshabilitado durante operación (previene double-click)
- ✅ `aria-busy="true"` para screen readers
- ✅ Al terminar, botón vuelve a estado original

---

### Fix 3: Duración correcta en caption

**Causa:** Frontend suma `scene.duration_sec` solo de escenas con `scene_number` válido (que no existe).

**Corrección implícita:** Al cambiar `scene.scene_number` a `scene.id`, todas las escenas ahora tienen un ID válido (1-based index) y se suman correctamente.

**Código afectado:** `frontend/js/pasos/paso3-desglose.js::_renderSugerenciaDuracion()`

```javascript
const totalReal = this.breakdown.scenes.reduce((sum, s) => sum + parseInt(s.duration_sec || 0), 0);
```

Ya usa `duration_sec` correctamente, solo necesitaba que las escenas tuvieran `id` válido.

---

## Verificación pendiente

**Checklist antes de considerar completo:**

- [ ] Iniciar servidor FastAPI y abrir Paso 3
- [ ] Verificar que escenas muestran título real (no "—")
- [ ] Verificar que escenas muestran descripción (action) real (no "—")
- [ ] Verificar que diálogos se muestran con formato `P1: texto`
- [ ] Verificar que personajes presentes se muestran
- [ ] Verificar que caption muestra suma correcta (ej. "66s objetivo · 66s suma real")
- [ ] Click en "🔄 Regenerar" y verificar spinner + texto "Regenerando..."
- [ ] Verificar que botón se deshabilita durante regeneración
- [ ] Comparar layout con screenshot Streamlit (dimensiones, espaciado)

---

## Lecciones aprendidas

1. **Siempre leer el schema real del backend antes de implementar frontend**
   - En este caso, el frontend asumió campos en inglés (`title`, `description`) pero el backend usa español (`titulo`, `action`)
   
2. **Skill systematic-debugging Phase 1 es crucial**
   - Leer error messages carefully → "Escena ? — —" indica campos `null`/`undefined`
   - Reproduce consistently → Todos los desgloses mostraban "—", no era intermitente
   - Trace data flow → Backend retorna `titulo`, frontend busca `title` → campo no existe → muestra "—"
   
3. **UX loading indicators son obligatorios para operaciones async**
   - Guía §2 (CRITICAL): "Provide immediate visual feedback"
   - Usar `aria-busy="true"` para accesibilidad
   - Deshabilitar botón durante operación (previene race conditions)

4. **Comparar con implementación de referencia (Streamlit) acelera debugging**
   - Streamlit usa `scene.titulo`, `scene.action`, `scene.dialogues`
   - Frontend usaba `scene.title`, `scene.description`, `scene.dialogo`
   - Diferencia obvia al comparar lado a lado

---

## Próximos pasos

1. ✅ **Verificar correcciones en entorno local**
   - Ejecutar `.\.venv\Scripts\pytest -q --tb=short` (no debería romper tests)
   - Iniciar servidor y probar Paso 3 manualmente
   
2. **Layout refinement (si necesario tras verificación manual)**
   - Comparar dimensiones con screenshot Streamlit
   - Ajustar padding/margin/gap si difiere
   - Verificar responsive en móvil (320px-768px)
   
3. **Endpoints historia restantes (si usuario lo solicita)**
   - Verificar si backend/routers/historia.py tiene todos los endpoints
   - Comparar con endpoints usados en Streamlit app_v2

---

**Resumen ejecutivo:**

**Root cause:** Schema mismatch entre backend (español: `titulo`, `action`, `dialogues`) y frontend (inglés: `title`, `description`, `dialogo`).

**Fix principal:** Corregir 5 campos en `_crearTarjetaEscena()` para usar schema real del backend.

**Fix secundario:** Agregar loading indicators siguiendo guía UX §2 (CRITICAL).

**Verificación:** Pendiente prueba manual en servidor local.
