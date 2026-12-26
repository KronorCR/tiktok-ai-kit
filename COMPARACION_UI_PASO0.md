# Comparación UI Paso 0: Streamlit vs FastAPI

## Objetivo
Migrar UI de `src/ui/pasos_inicio.py::_render_paso_0_inicio()` a FastAPI manteniendo diseño IDÉNTICO pixel por pixel.

## Streamlit (REFERENCIA) - Líneas 342-840 pasos_inicio.py

### Orden de elementos:

1. **Hero Section** (`render_hero_inicio()` de theme.py)
   - Iframe 160px height
   - Canvas con partículas animadas (24 puntos flotantes)
   - Mesh gradient animado (14s ease-in-out)
   - Glow que sigue el mouse (--mx, --my CSS vars)
   - Eyebrow: dot verde pulsante + "Estudio de Producción Vertical · 9:16"
   - Title: "De una idea a tu próximo TikTok viral, escena por escena"
   - Subtitle: "Elige tu punto de partida abajo..."

2. **Texto intro**
   - `st.write("Configura tu video en 3 pasos (todo visible):")`

3. **Grid 3 tarjetas modo** (`st.columns(3, gap="large")`)
   - Cada tarjeta: `st.container(border=True)`
   - **Tarjeta 1: Nueva historia**
     - `st.subheader(f"{icono} {titulo}")`
     - `st.write(descripcion)`
     - `st.caption(f"Requisito: **{requiere}**")`
     - Badge activo si es el modo: `st.success("Modo seleccionado actualmente")`
     - `st.text_area` para idea (height=95, 4 rows)
     - Botón "💡 Sugiéreme 3 ideas" (nuevo, usa `_generar_3_ideas`)
     - Si hay sugerencias: render 3 botones de idea para elegir
     - Botón "Elegir Nueva historia" (primary si activo, secondary si no)
     - Si activo + idea: botón "✨ Expandir idea → ficha"
     - Si hay ficha expandida: formulario editable con expanders (Tesis, Hook, Personajes, Beats)
     - Botón "💾 Guardar cambios en ficha"
   
   - **Tarjeta 2: Remake**
     - Mismo header que tarjeta 1
     - `st.file_uploader("Sube video (.mp4, .mov, .webm)")`
     - `st.selectbox` para videos existentes
     - Indicador visual: `st.success("✅ Video listo")` o `st.error("⚠️ Falta video")`
     - Botón "Elegir Remake" (disabled si no hay video)
   
   - **Tarjeta 3: Segunda parte**
     - Idéntica a Remake pero key diferente

4. **Separador** (`st.divider()`)

5. **Selector de idioma**
   - `st.markdown("### 2️⃣ ¿En qué idioma quieres tu TikTok?")`
   - `st.caption("Diálogos, voces y publicación...")`
   - `st.columns(len(IDIOMAS_V2))` → 4 columnas (es-419, en-US, fr-FR, de-DE)
   - Cada columna:
     - `st.markdown(md_html(f"""<div>...</div>"""))` con:
       - Bandera (28px emoji)
       - Nombre idioma (Archivo bold)
       - Frase ejemplo (italic, xs)
       - Badge "✓ ELEGIDO" si activo
     - `st.button("Elegir")` o `st.button("✅")`

6. **Separador** (`st.markdown("---")`)

7. **Slider de duración**
   - `st.markdown("### 3️⃣ ¿Qué duración objetivo...")`
   - Slider HTML custom fluido (160 líneas HTML+CSS+JS inline)
     - Display grande: `{mins}:{secs:02d}` (48px monospace)
     - Barra "rollo de película" con gradiente progress
     - Input range 40-120, step=1
     - Eventos: mousedown/touchstart → input → mouseup/touchend
     - Al soltar: redondea a múltiplo de 6
     - postMessage a Streamlit parent
     - Context box: texto dinámico según rango
     - Suggestion box: "1 parte" o "2 partes" según umbral 72*1.15
   - `st.number_input("Ajuste fino")` para valor exacto

8. **Separador** (`st.markdown("---")`)

9. **Validación y botón Continuar**
   - Validar: modo_ok, idioma_ok, duracion_ok
   - Si nueva_historia: validar idea_ok
   - Si !todo_ok: `st.caption("⚠️ Completa los 3 campos...")`
   - Si todo_ok: `st.button("Continuar a Paso 1: Estilo →", type="primary")`
     - onClick: `marcar_paso_completo(proyecto, "inicio")` + `proyecto["paso_actual"] = "estilo"` + guardar + rerun

## FastAPI (ACTUAL) - frontend/js/pasos/paso0-inicio.js

### Implementación actual:

✅ Hero section básico (sin canvas particles, sin glow mouse)
✅ Grid 3 tarjetas modo
✅ Text area para idea
✅ File input para videos
✅ Indicadores success/error
✅ Selector idioma 4 columnas
✅ Slider duración (delegado a slider-duracion.js)
✅ Botón Continuar con validación

### FALTANTES que necesito agregar:

❌ Hero: Canvas con partículas animadas
❌ Hero: Glow que sigue el mouse
❌ Botón "💡 Sugiéreme 3 ideas" + render de sugerencias
❌ Botón "✨ Expandir idea → ficha"
❌ Formulario editable de ficha expandida (expanders)
❌ Selectbox para videos existentes (Remake/Segunda parte)
❌ Redondeo a múltiplo de 6 en slider
❌ Context box dinámico en slider
❌ Number input "Ajuste fino" junto al slider
❌ Chips HTML para ideal_para (en ficha)

## Plan de corrección

### Paso 0A: Hero con canvas particles
- Crear `hero-particles.js` con canvas animation (24 puntos flotantes)
- Integrar en paso0-inicio.js
- CSS: glow con CSS vars --mx, --my actualizadas en mousemove

### Paso 0B: Funcionalidad "Sugerir ideas"
- Endpoint backend `/api/historia/sugerir-ideas` (GET, query: estilo_nombre)
- Render 3 botones de idea
- onClick: actualizar idea_inicial + guardar + re-render

### Paso 0C: Funcionalidad "Expandir idea"
- Endpoint backend `/api/historia/expandir-idea` (POST, body: idea, estilo_data, duracion_s)
- Render formulario editable con secciones colapsables
- Botón "Guardar cambios en ficha"

### Paso 0D: Selectbox videos existentes
- Endpoint backend `/api/session/videos-disponibles` (GET)
- Render selectbox HTML custom con opciones
- Integrar en tarjetas Remake/Segunda parte

### Paso 0E: Ajustes slider duración
- Verificar redondeo a múltiplo de 6
- Agregar context box dinámico
- Agregar number input "Ajuste fino" al lado

## Estado actual
- ✅ CSS completo paso0-inicio.css creado
- ⏳ JS necesita agregar funcionalidades faltantes
- ⏳ Backend necesita 3 endpoints nuevos

## Próximos pasos
1. Crear hero-particles.js
2. Implementar endpoints backend
3. Actualizar paso0-inicio.js con funcionalidades faltantes
4. Testing visual comparando Streamlit vs FastAPI lado a lado
