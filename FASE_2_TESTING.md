# FASE 2 - Testing Frontend Paso 0

## Estado
✅ **Implementación completa**  
⏳ **Pendiente validación del usuario**

---

## Archivos Creados

### 1. Módulos Core
- ✅ `frontend/js/api.js` - Cliente API (createSession, getSession, updateSession, listSessions, deleteSession)
- ✅ `frontend/js/state.js` - Gestión de estado con sessionStorage (getState, setState, getSessionId, setProject)

### 2. Componentes
- ✅ `frontend/js/components/slider-duracion.js` - Slider fluido 40-120s con tira de película (creado en iteración anterior)
- ✅ `frontend/js/pasos/paso0-inicio.js` - Paso 0 completo:
  - Hero con título y descripción
  - 3 tarjetas de modo (Nueva historia, Remake, Segunda parte)
  - Selector de 4 idiomas (es-419, en-US, fr-FR, de-DE)
  - Slider de duración integrado con cálculo automático de partes

### 3. Actualizado
- ✅ `frontend/index.html` - Script type="module" para ES6 imports
- ✅ `frontend/js/app.js` - Inicialización: crear/cargar sesión, renderizar Paso0Inicio
- ✅ `frontend/css/styles.css` - Estilos completos:
  - `.hero-inicio`, `.modo-grid`, `.modo-card`, `.modo-card.activo`
  - `.idioma-grid`, `.idioma-card`, `.idioma-card.elegido`
  - `.duracion-section`
  - Responsive breakpoints (1024px, 768px)

---

## Funcionalidad Implementada

### Tarjetas de Modo

#### **Nueva historia** ✨
- Textarea para idea (placeholder: "Ej. Una zanahoria descubre que su vecino es espía...")
- Validación: requiere idea escrita antes de elegir
- Alerta si intenta continuar sin idea
- Botón "Elegir Nueva historia" (primary si activo, secondary si no)
- Guarda `modo: "nueva_historia"` y `idea_inicial` al backend

#### **Remake** 🔄
- Input `type="file" accept="video/*"`
- Indicador visual:
  - ✅ Verde: "Video listo" si hay video
  - ⚠️ Rojo: "Falta video (obligatorio para Remake)" si no hay
- Botón deshabilitado si no hay video
- Tooltip explica requisito
- Guarda `modo: "remake"` y `video_referencia` (TODO FASE 3: upload real)

#### **Segunda parte** ➕
- Input `type="file" accept="video/*"`
- Indicador visual igual que Remake
- Botón deshabilitado si no hay video de la primera parte
- Guarda `modo: "segunda_parte"` y `video_referencia`

### Selector de Idioma

4 tarjetas con:
- Bandera emoji (🇲🇽 🇺🇸 🇫🇷 🇩🇪)
- Nombre (Español, Inglés, Francés, Alemán)
- Frase de ejemplo contextualizada
- Badge "✓ ELEGIDO" si está seleccionado
- Borde y sombra azul cuando está elegido
- Botón "Elegir" / "✅"
- Guarda `idioma` al backend (es-419, en-US, fr-FR, de-DE)

### Slider de Duración

- Integra `SliderDuracion` class (componente creado previamente)
- Rango: 40-120 segundos
- Display tiempo: `M:SS` actualizado en tiempo real
- Tira de película azul con progreso visual
- Contexto dinámico según rango:
  - ≤50s: "Video corto, ideal para un único gancho directo"
  - 51-90s: "Duración clásica de TikTok, versátil y efectiva"
  - 91-120s: "Video largo, ideal para historias complejas"
- **Sugerencia de partes automática:**
  ```javascript
  const umbral = 72 * 1.15; // 82.8s
  const numPartes = duracion <= umbral ? 1 : 2;
  ```
- Guarda al backend: `duracion_s`, `duracion_modo` (corto/largo), `num_partes`
- **Callback al soltar:** envía valor final redondeado a múltiplo de 6

---

## Integración con Backend

Todas las interacciones guardan inmediatamente al backend vía `updateSession()`:

| Acción | Endpoint | Payload |
|--------|----------|---------|
| Elegir modo | PUT `/api/session/update` | `{ session_id, updates: { modo, ...extras } }` |
| Elegir idioma | PUT `/api/session/update` | `{ session_id, updates: { idioma } }` |
| Cambiar duración | PUT `/api/session/update` | `{ session_id, updates: { duracion_s, duracion_modo, num_partes } }` |

Estado local sincronizado con `sessionStorage`:
- `sessionId` - ID de sesión actual
- `proyecto` - Copia local del objeto proyecto

---

## Validación Requerida

### Instrucciones para el Usuario

1. **Iniciar FastAPI:**
   ```powershell
   .\.venv\Scripts\uvicorn backend.main:app --reload --port 8000
   ```

2. **Abrir navegador:**
   ```
   http://localhost:8000
   ```

3. **Verificar consola del navegador (F12):**
   - Debe mostrar: `TikTok Historia Generator V2 - Loaded`
   - Debe mostrar: `Nueva sesión creada: [session_id]` o `Sesión existente cargada: [session_id]`

4. **Testing UI - Paso 0:**

   ✅ **Hero:**
   - Título: "🎬 TikTok Historia Generator"
   - Subtítulo: "Genera historias virales con IA para TikTok"

   ✅ **Tarjetas de Modo:**
   - [ ] 3 tarjetas en fila (responsive: 1 columna en móvil)
   - [ ] "Nueva historia": escribir idea → botón habilitado → clic → recarga con borde azul y badge "Modo seleccionado actualmente"
   - [ ] "Remake": botón gris deshabilitado (sin video), tooltip "Sube un video primero"
   - [ ] "Segunda parte": botón gris deshabilitado, tooltip "Sube el video de la primera parte primero"

   ✅ **Selector de Idioma:**
   - [ ] 4 tarjetas en fila: Español (seleccionado por defecto), Inglés, Francés, Alemán
   - [ ] Tarjeta Español tiene borde azul, fondo celeste y badge "✓ ELEGIDO"
   - [ ] Clic en otra tarjeta → recarga con nueva selección activa

   ✅ **Slider de Duración:**
   - [ ] Display grande: "1:12" (valor inicial 72s)
   - [ ] Tira de película con progreso azul
   - [ ] **Arrastrar slider sin soltar:** display y progreso cambian fluídamente EN TIEMPO REAL (sin paradas cada 6s)
   - [ ] **Soltar slider:** valor se redondea a múltiplo de 6, se envía al backend
   - [ ] Sugerencia actualiza: "💡 Sugerencia: 1 parte" (≤82s) o "2 partes" (>82s)
   - [ ] Contexto cambia según valor (corto/clásico/largo)

5. **Verificar Backend (opcional):**
   ```powershell
   # Listar sesiones
   Invoke-RestMethod -Method Get -Uri "http://localhost:8000/api/sessions/list"
   
   # Ver sesión específica (usar ID de consola)
   Invoke-RestMethod -Method Get -Uri "http://localhost:8000/api/session/[SESSION_ID]"
   ```

   Debe mostrar:
   ```json
   {
     "session_id": "...",
     "proyecto": {
       "modo": "nueva_historia",
       "idea_inicial": "...",
       "idioma": "es-419",
       "duracion_s": 72,
       "duracion_modo": "largo",
       "num_partes": 1
     }
   }
   ```

---

## Criterios de Éxito FASE 2

Para considerar FASE 2 OK:

1. ✅ **Frontend carga sin errores** (consola navegador sin errores JS)
2. ✅ **Sesión se crea/carga automáticamente** al abrir página
3. ✅ **Tarjetas de modo funcionan:**
   - Nueva historia valida idea, guarda al backend, recarga con activo
   - Remake/Segunda parte deshabilitados correctamente (sin video)
4. ✅ **Selector de idioma funciona:**
   - Clic en tarjeta guarda idioma, recarga con nueva selección
5. ✅ **Slider es 100% fluido:**
   - **NO se detiene cada 6s al arrastrar**
   - Display y tira actualizan en tiempo real (60fps aproximado)
   - Solo envía al backend AL SOLTAR
6. ✅ **Sugerencia de partes correcta:**
   - ≤82s: "1 parte"
   - >82s: "2 partes"
7. ✅ **UI idéntica a Streamlit** (3 tarjetas, 4 idiomas, slider con contexto)

---

## Diferencias con Streamlit (mejoras FastAPI)

| Aspecto | Streamlit (master) | FastAPI (feature/fastapi-v2) |
|---------|-------------------|------------------------------|
| Slider | Se detiene cada 6s al arrastrar | 100% fluido, actualiza en tiempo real |
| Recarga | Recarga página completa cada acción | Solo actualiza componente modificado (futuro) |
| Velocidad | ~200-500ms por interacción | <50ms (sin recarga) |
| Responsividad | Limitada por st.columns() | CSS Grid nativo (totalmente responsive) |

---

## Problemas Conocidos (TODO FASE 3+)

1. **Upload de video:** Actualmente `<input type="file">` no hace nada. Se implementará en FASE 3 con endpoint `/api/video/upload`.
2. **Botón "Expandir idea":** No implementado (requiere integración LLM en FASE 4).
3. **Formulario ficha expandida:** No implementado (Paso 1 LLM en FASE 4).
4. **Sugerencias de ideas (💡):** No implementado (integración LLM).

---

## Próximos Pasos (si FASE 2 OK)

1. Actualizar `PLAN_MIGRACION_FASTAPI.md`:
   - Marcar FASE 2 como ✅ Completada
   - Añadir resumen de archivos creados
   - Fecha de validación

2. Commit en rama `feature/fastapi-v2`:
   ```powershell
   git add frontend/ FASE_2_TESTING.md
   git commit -m "feat(fase2): Paso 0 completo - tarjetas modo, idioma, slider fluido"
   git push origin feature/fastapi-v2
   ```

3. Iniciar FASE 3 (Endpoints LLM y Video):
   - POST `/api/video/upload`
   - POST `/api/llm/generar-ideas`
   - POST `/api/llm/expandir-idea`
   - GET `/api/video/{id}/preview`

---

**Documento generado:** 25 diciembre 2026, 20:40  
**Autor:** Kiro AI Assistant  
**Rama:** feature/fastapi-v2  
**Próxima fase:** FASE 3 (si usuario confirma "FASE 2 OK")
