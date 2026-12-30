# Test Visual: Sidebar Colapsable

## Cambios implementados

### 1. Acordeones colapsables (`<details>` / `<summary>`)
- **Herramientas técnicas** (🧠) - colapsado por defecto
- **Métricas** (📊) - colapsado por defecto  
- **Nombre del proyecto** (📌) - **abierto** por defecto (`open` attribute)
- **Reanudar sesión** - colapsado por defecto

### 2. Estilos CSS agregados
```css
.k-expander              /* Contenedor del acordeón */
.k-expander[open]        /* Estado expandido */
.k-expander-header       /* Header clickeable */
.k-expander-icon         /* Flecha que rota 90° al abrir */
.k-expander-title        /* Título del acordeón */
.k-expander-content      /* Contenido colapsable */
.input-sidebar           /* Input de texto para nombre proyecto */
```

### 3. Funcionalidad JavaScript
- **Flecha rotante**: `▶` rota 90° cuando se expande (transición 160ms)
- **Hover effect**: Background rgba(99,102,241,0.08) al pasar el mouse
- **Estado visual**: Border y background cambian cuando está abierto
- **Guardado automático**: Input de nombre guarda al perder foco (blur)

### 4. Componentes migrados desde Streamlit
✅ `st.expander("🧠 Herramientas técnicas")` → `<details class="k-expander">`
✅ `st.text_input("📌 Nombre del proyecto")` → `<input class="input-sidebar">`
✅ `st.caption()` → `<p class="sidebar-caption">`
✅ `st.button()` → `<button class="btn-sidebar">`

## Cómo probar

### Paso 1: Iniciar servidor
```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### Paso 2: Abrir navegador
```
http://localhost:8000
```

### Paso 3: Verificar sidebar

**Visual checks:**
- [ ] Sidebar izquierdo está a 280px de ancho
- [ ] Logo "🎬 TikTok AI Kit" en el header
- [ ] Stepper vertical con pasos 0-8
- [ ] Paso actual resaltado con borde azul y shadow
- [ ] 4 acordeones colapsables visibles

**Interaction checks:**
- [ ] Click en "🧠 Herramientas técnicas" → se expande
- [ ] Click nuevamente → se colapsa
- [ ] Flecha `▶` rota 90° al expandir
- [ ] Hover en header del acordeón → background sutil azul
- [ ] "📌 Nombre del proyecto" abierto por defecto
- [ ] Input de nombre funciona y guarda al hacer blur
- [ ] Botón "Liberar RAM" en Herramientas funciona (alerta)
- [ ] "Reanudar sesión" muestra otras sesiones si existen

**Estado del acordeón:**
- [ ] Cerrado: Border gris rgba(148,163,184,0.14)
- [ ] Abierto: Border azul rgba(99,102,241,0.24), background más opaco

### Paso 4: DevTools Console
```javascript
// Verificar que no hay errores de JavaScript
// Verificar que eventos están registrados
document.getElementById('input-nombre-proyecto')
document.getElementById('btn-liberar-bge')
```

## Comparación con Streamlit

| Característica | Streamlit (`src/ui/sidebar.py`) | FastAPI (actual) |
|----------------|--------------------------------|------------------|
| Acordeones | `st.expander()` | `<details>` nativo HTML5 |
| Input texto | `st.text_input()` | `<input class="input-sidebar">` |
| Guardado | Automático con `st.session_state` | Manual con `fetch()` al blur |
| Estado colapsado | Controlado por `expanded=False` | Controlado por `open` attribute |
| Estilo | Streamlit theme | Custom CSS variables |

## Resultado esperado

El sidebar debe verse **visualmente idéntico** al de Streamlit pero con comportamiento de acordeones nativos HTML (`<details>`). Los usuarios pueden:

1. Colapsar secciones que no usan frecuentemente (Herramientas, Métricas)
2. Mantener visible el nombre del proyecto (abierto por defecto)
3. Ver el stepper vertical siempre expandido (no colapsable)
4. Expandir "Reanudar sesión" solo cuando necesiten cambiar de proyecto

## Troubleshooting

**Si los acordeones no colapsan:**
- Verificar que `frontend/css/sidebar.css` tiene los estilos `.k-expander`
- Verificar que el navegador soporta `<details>` (todos los modernos lo hacen)
- Verificar que no hay conflictos de CSS con `z-index` o `overflow`

**Si la flecha no rota:**
- Verificar que `.k-expander[open] .k-expander-icon` tiene `transform: rotate(90deg)`
- Verificar que `transition: transform 160ms ease` está aplicado

**Si el input no guarda:**
- Verificar en DevTools Console que no hay errores 404 en `/api/session/update`
- Verificar que el evento `blur` está registrado
- Verificar que `proyecto.session_id` existe en el estado

## Próximos pasos

Una vez verificado el sidebar colapsable:
- [ ] Continuar con Fix A y Fix B (duración escenas)
- [ ] Migrar pasos restantes (5-8)
- [ ] Comparar UX completa entre Streamlit y FastAPI
