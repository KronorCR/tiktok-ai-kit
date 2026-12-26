# Implementación del Sidebar - Réplica Exacta de app_v2.py

## ✅ Completado

### 1. Lógica de Sesiones Corregida

**ANTES (INCORRECTO)**:
```javascript
// frontend/js/app.js - líneas 190-210
let sessionId = getSessionId();
if (sessionId) {
    const response = await getSession(sessionId);  // ✗ Auto-carga
    proyecto = response.proyecto;
}
```

**AHORA (CORRECTO - Replica app_v2.py líneas 394-399)**:
```javascript
// frontend/js/app.js - líneas 184-200
// SIEMPRE crear proyecto nuevo al inicio
const response = await createSession({
  modo: null,
  idioma: 'es-419',
  duracion_s: 72,
  duracion_modo: 'largo',
  num_partes: 1,
  paso_actual: 'inicio',
  pasos_completos: []
});
```

### 2. Sidebar Implementado

**Archivo**: `frontend/js/components/sidebar.js`

**Componentes replicados de `src/ui/sidebar.py`**:

#### Header (líneas 192-204):
- Logo con icono 🎬
- Modo del proyecto
- Estado de nube (siempre "Modo local" en frontend)

#### Stepper Vertical (líneas 11-62):
- 9 pasos con estados: done, active, pending
- Dots con checkmarks para completos
- Conectores entre pasos
- Colores y estilos exactos de `sidebar.py`

#### Resumen (líneas 206-212):
- Pill con progreso "X / 9 pasos completos"
- Chips con estilo y motor

#### Botón "✨ Nuevo proyecto" (líneas 214-234):
- Crea sesión nueva
- Reemplaza `st.session_state["proyecto"]`
- Recarga página

#### Selector "Reanudar sesión" (líneas 236-282):
- Lista todas las sesiones guardadas
- Excluye sesión actual
- Formato: `📌 Nombre · modo · paso`
- Botón "📂 Cargar sesión"
- Reemplaza proyecto actual y recarga

### 3. Endpoint Nuevo

**Archivo**: `backend/routers/session.py`

```python
@router.get("/sessions/list")
async def list_sessions():
    """Listar todas las sesiones"""
    sesiones = listar_sesiones()
    return {"total": len(sesiones), "sesiones": sesiones}
```

### 4. CSS del Sidebar

**Archivo**: `frontend/css/sidebar.css` (278 líneas)

Réplica exacta de los estilos en `src/ui/sidebar.py` líneas 36-82:
- `.k-stepper`, `.k-step`, `.k-step-dot`
- `.k-sb-header`, `.k-logo`, `.k-logo-icon`
- `.k-pill`, `.k-chips`, `.k-chip`
- `.btn-sidebar`, `.select-sidebar`
- Estados: `--done`, `--active`, `--pend`

### 5. Layout HTML

**Archivo**: `frontend/index.html`

```html
<div id="app">
  <!-- Sidebar izquierdo -->
  <aside id="sidebar" class="app-sidebar">
    <!-- Se renderiza dinámicamente -->
  </aside>
  
  <!-- Contenido principal -->
  <main class="app-main">
    <div class="container">
      <!-- Pasos 0-8 -->
    </div>
  </main>
</div>
```

**CSS**:
```css
#app { display: flex; flex-direction: row; }
.app-sidebar { width: 280px; min-width: 280px; }
.app-main { flex: 1; }
```

## 🔧 Cambios en Archivos Existentes

### `frontend/js/app.js`
- ❌ Eliminar lógica de auto-carga de sesión
- ✅ Crear sesión nueva SIEMPRE
- ✅ Importar `renderSidebar` de `sidebar.js`
- ✅ Llamar `await renderSidebar()` después de crear sesión

### `frontend/index.html`
- ✅ Agregar `<aside id="sidebar">`
- ✅ Envolver contenido en `<main class="app-main">`
- ✅ Importar `sidebar.css`
- ❌ Eliminar script de debug temporal

### `backend/main.py`
- ✅ Fix catch-all: `full_path.startswith("api")` (sin `/`)

## 📊 Comparación con app_v2.py

| Funcionalidad | app_v2.py (Streamlit) | FastAPI + JS |
|---------------|----------------------|--------------|
| **Inicio** | Crear proyecto nuevo SIEMPRE | ✅ Idéntico |
| **Sidebar stepper** | HTML + CSS inline | ✅ Idéntico |
| **Botón nuevo** | `st.button` → `on_nuevo()` → `st.rerun()` | ✅ Equivalente |
| **Selector sesión** | `st.selectbox` + `st.button` | ✅ Idéntico |
| **Cargar sesión** | `on_cargar()` → reemplazar `st.session_state` | ✅ Equivalente |
| **Formato labels** | `f"📌 {nombre} · {modo} · {paso}"` | ✅ Idéntico |
| **Excluir actual** | `[s for s in sesiones if s["session_id"] != proyecto["session_id"]]` | ✅ Idéntico |

## 🧪 Testing

**Pasos para verificar**:

1. Refrescar `http://localhost:8000`
2. Verificar que se crea sesión NUEVA (no carga la anterior)
3. Verificar sidebar visible a la izquierda
4. Verificar stepper con 9 pasos
5. Probar botón "✨ Nuevo proyecto"
6. Si hay sesiones guardadas, probar selector y botón "📂 Cargar sesión"

## 📝 Notas

- **NO usar localStorage** para "recordar última sesión"
- **Usuario controla** cuándo cargar sesión existente
- **Replicar comportamiento exacto** de Streamlit (crear nuevo → sidebar → selector)
- **NO agregar features** no presentes en `app_v2.py`

## ✅ Commit

```
feat: Implementar sidebar con lógica exacta de app_v2.py

- Crear sesión nueva SIEMPRE al inicio (no auto-cargar)
- Sidebar con stepper vertical y selector de sesiones
- Endpoints: GET /api/sessions/list
- Botones: Nuevo proyecto y Cargar sesión
- CSS completo del sidebar replicando ui/sidebar.py
- Eliminar lógica incorrecta de auto-carga de sesión
```

Hash: `48a3d5b`
