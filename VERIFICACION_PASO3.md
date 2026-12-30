# Verificación Paso 3 - Instrucciones

## Resumen de cambios aplicados

### Bugs corregidos

| Bug | Causa | Fix aplicado |
|-----|-------|--------------|
| Escenas muestran "—" en título | Frontend buscaba `scene.title` (no existe) | Cambiar a `scene.titulo` |
| Escenas muestran "—" en descripción | Frontend buscaba `scene.description` (no existe) | Cambiar a `scene.action` |
| Escenas muestran "Escena ?" | Frontend buscaba `scene.scene_number` (no existe) | Cambiar a `scene.id` |
| Diálogos no se muestran | Frontend buscaba `scene.dialogo` string único | Iterar `scene.dialogues` array |
| Personajes no se muestran | Frontend buscaba `scene.characters_involved` | Cambiar a `scene.characters_present` |
| Sin loading al regenerar | Botón no mostraba feedback visual | Agregar spinner inline + aria-busy |

### Archivos modificados

- `frontend/js/pasos/paso3-desglose.js` — Corregir schema y agregar loading
- `frontend/css/paso3-desglose.css` — Agregar `.spinner-inline`
- `PASO3_BUGS_CORREGIDOS.md` — Documentación debugging sistemático

### Commit

```
e971f56 - fix: Corregir schema mismatch Paso 3 y agregar loading indicators
```

---

## Checklist de verificación manual

### Pre-requisitos

1. Iniciar servidor FastAPI:
   ```powershell
   cd c:\ProyectoTikTok
   .\.venv\Scripts\activate
   uvicorn backend.main:app --reload
   ```

2. Abrir navegador en `http://localhost:8000`

### Tests funcionales

#### Test 1: Generación inicial de desglose

1. ✅ Navegar a Paso 0 → Elegir "Nueva historia"
2. ✅ Paso 1 → Elegir estilo (ej. "Animales marinos")
3. ✅ Paso 2 → Generar 3 versiones y elegir una
4. ✅ Paso 3 → Verificar que se muestra loading spinner grande con texto "⏳ Generando desglose escena por escena con IA..."
5. ✅ Esperar 30-60 segundos
6. ✅ **Verificar que escenas muestran:**
   - Título real (ej. "El descubrimiento") en lugar de "—"
   - Descripción (action) real en lugar de "—"
   - Número de escena (ej. "Escena 1") en lugar de "Escena ?"
   - Duración correcta (ej. "7s")

#### Test 2: Diálogos y personajes

1. ✅ En cualquier escena generada, verificar que se muestra:
   - **Diálogos:** con formato `P1: texto del diálogo` (si la escena tiene diálogos)
   - **Personajes:** lista "P1, P2" debajo de la descripción
   - **Escenario y encuadre:** "Escenario: X · Encuadre: Y"

#### Test 3: Caption de duración

1. ✅ Verificar que el caption arriba de "1. Tus personajes" muestra:
   - "⏱️ Duración evaluada: **66s** objetivo · suma real del desglose: **66s** (ritmo adecuado)."
   - Los dos números deben ser coherentes (pueden diferir ligeramente, pero no 66s vs 30s)

#### Test 4: Loading indicator en botón Regenerar

1. ✅ Scroll hasta el header del Paso 3
2. ✅ Click en botón "🔄 Regenerar"
3. ✅ **Verificar inmediatamente:**
   - Botón muestra spinner inline girando (círculo blanco)
   - Texto cambia a "Regenerando..."
   - Botón está deshabilitado (no se puede hacer click)
4. ✅ Esperar a que termine la generación (30-60s)
5. ✅ **Verificar que:**
   - Botón vuelve a "🔄 Regenerar"
   - Botón vuelve a estar habilitado
   - Escenas se actualizaron con nuevos títulos/descripciones

#### Test 5: Selector de Hook

1. ✅ Verificar que se muestran 3 hooks con categorías (ej. "reproche/aviso")
2. ✅ Click en un hook NO elegido
3. ✅ Verificar que:
   - Se muestra mensaje "Se actualizó el diálogo de la Escena 1."
   - Hook elegido muestra "✅ Elegido"
   - Card del hook elegido tiene borde azul

#### Test 6: Personajes

1. ✅ Verificar que se muestran 1-4 personajes en grid
2. ✅ Cada personaje debe mostrar:
   - Nombre (ej. "Marina")
   - Chip con rasgo (ej. "curiosa")
   - ID (ej. `P1`)
   - Rol (ej. "protagonista")
   - Edad (ej. "25 años")

---

## Tests de regresión (opcional)

Si tienes tiempo, verificar que los pasos anteriores siguen funcionando:

- [ ] Paso 0: Modal de selección funciona
- [ ] Paso 1: Selector de estilo funciona
- [ ] Paso 2: Generación de 3 versiones funciona
- [ ] Paso 2: Tabs Ollama/Gemini funcionan

---

## Problemas conocidos pendientes

### Layout vs Streamlit

**Estado:** No ajustado en este commit (prioridad baja)

**Razón:** Los bugs críticos (campos "—", duración incorrecta, sin loading) tienen mayor impacto que dimensiones/espaciado.

**Para ajustar layout:**
1. Tomar screenshot del Paso 3 en Streamlit corriendo `streamlit run src/app_v2.py`
2. Comparar dimensiones de:
   - Cards de personajes (ancho, padding, border-radius)
   - Cards de hooks (altura mínima, espaciado)
   - Cards de escenas (padding, margin-bottom)
3. Ajustar CSS en `frontend/css/paso3-desglose.css`

### Endpoints historia

**Pregunta del usuario:** "me gustaria saber si estan en implementacion los api rest de historia"

**Respuesta:** 

Endpoints implementados en `backend/routers/historia.py`:

- ✅ `POST /api/historia/generar-ideas` (Paso 0 Nueva Historia)
- ✅ `POST /api/historia/expandir-idea` (Paso 0 → Paso 2)
- ✅ `POST /api/historia/generar-versiones` (Paso 2)
- ✅ `POST /api/historia/generar-desglose` (Paso 3) ← Usado en este fix
- ✅ `POST /api/historia/generar-personajes` (Paso 4)
- ✅ `POST /api/historia/generar-versiones-remake` (Paso 0 Remake/Segunda Parte)
- ✅ `GET /api/historia/extraer-frames` (Paso 0 Remake)
- ✅ `GET /api/historia/prompt-extraccion-gemini` (Paso 0 Remake)

Todos los endpoints llaman a funciones de `src/` sin duplicar lógica, como piden las reglas del proyecto.

---

## Si encuentras bugs adicionales

1. **Captura screenshot** del bug (muy importante para diagnosis)
2. **Abre DevTools** (F12) → pestaña Console → captura errores en rojo
3. **Abre DevTools** → pestaña Network → busca request fallido (HTTP 500/400) → captura Response
4. Envía:
   - Screenshot del bug
   - Consola de errores
   - Response del endpoint (si aplica)
   - Pasos exactos para reproducir

---

## Próximos pasos sugeridos

Después de verificar que el Paso 3 funciona correctamente:

### Opción 1: Implementar Paso 4 (Personajes)

Referencia: `src/ui/pasos_produccion.py::_render_paso_4_personajes()` línea 720+

**Endpoint ya implementado:** `POST /api/historia/generar-personajes`

**Frontend pendiente:**
- `frontend/js/pasos/paso4-personajes.js`
- `frontend/css/paso4-personajes.css`

### Opción 2: Pulir UX de pasos ya implementados

Consultar `skill::ui-ux-pro-max` para:
- Animaciones de transición entre pasos
- Mejoras de accesibilidad (focus management, aria-labels)
- Responsive refinement (320px-768px)
- Dark mode contrast (si aplica)

### Opción 3: Continuar con Paso 5+ (Locuciones, Clips, etc.)

Según prioridad del usuario.

---

## Contacto para dudas

Si algo no funciona como esperabas o encuentras un bug que no está documentado aquí, comparte:
1. Screenshot del problema
2. Logs de consola (F12 → Console)
3. Pasos exactos para reproducir

**Recuerda:** No cambiar la lógica de `src/` sin aprobación, los endpoints solo reciben/llaman a `src/` y responden, nada de lógica de negocio en JavaScript.
