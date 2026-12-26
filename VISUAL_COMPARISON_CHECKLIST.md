# Checklist de Comparación Visual: Streamlit vs FastAPI

## Cómo ejecutar la comparación

### Opción 1: Script automatizado con Playwright (requiere instalación)
```bash
# 1. Instalar Playwright (solo primera vez)
.\.venv\Scripts\pip install playwright
.\.venv\Scripts\playwright install chromium

# 2. Ejecutar comparación
.\run_comparison.ps1
```

### Opción 2: Comparación manual
```bash
# Terminal 1: Streamlit
.\.venv\Scripts\streamlit run src\app_v2.py --server.port 8501

# Terminal 2: FastAPI
.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000

# Abrir en navegador:
# - http://localhost:8501 (Streamlit)
# - http://localhost:8000 (FastAPI)
```

---

## ✅ CHECKLIST DE VERIFICACIÓN

### 🎨 **1. HERO SECTION (Paso 0)**

#### Estructura visual
- [ ] Altura del hero: ~152-160px
- [ ] Border radius: 14px
- [ ] Border: 1px sólido rgba(165, 180, 252, 0.22)
- [ ] Fondo: Gradiente lineal oscuro (#0C1120 → #141D33 → #0E1528)

#### Partículas animadas
- [ ] **Canvas visible** con id="hero-particles"
- [ ] **24 puntos** blancos/azulados (rgba(165, 180, 252, alpha))
- [ ] **Movimiento continuo** (vx: ±0.35, vy: ±0.25)
- [ ] **Wrap around edges** (puntos reaparecen del lado opuesto)
- [ ] **NO hay lag** en la animación (60 FPS)
- [ ] Tamaño de partículas: 1-2.6px radio

#### Mesh animado de fondo
- [ ] **Gradiente radial animado** visible detrás del contenido
- [ ] **Animación meshShift de 14s** (movimiento sutil de escala/posición)
- [ ] **Dos círculos de luz**: uno azul-violeta (22% 30%), otro azul (78% 70%)

#### Glow que sigue el mouse
- [ ] **Halo de luz** sigue el cursor dentro del hero
- [ ] **Tamaño del halo**: ~320px de radio
- [ ] **Color**: rgba(165, 180, 252, 0.16)
- [ ] **Transición suave** (200ms ease)

#### Texto del hero
- [ ] **Eyebrow**: "Estudio de Producción Vertical · 9:16"
  - Dot verde animado (7px, #4ADE80 con shadow)
  - Uppercase, 11.5px, color #A5B4FC
- [ ] **Título**: "De una idea a tu próximo TikTok viral..."
  - Font size: 30px
  - Font weight: 800
  - Color: #F8FAFC
  - Line height: 1.2
- [ ] **Subtítulo**: "Elige tu punto de partida..."
  - Font size: 14.5px
  - Color: #A3B1C6

#### Responsivo
- [ ] prefers-reduced-motion: Las partículas y mesh NO se animan

---

### 🎯 **2. TARJETAS DE MODO (Paso 0)**

- [ ] **3 tarjetas en grid** (Nueva historia, Remake, Segunda parte)
- [ ] **Iconos emoji** correctos: ✨, 🔄, ➕
- [ ] **Hover effect** (borde cambia de color)
- [ ] **Badge "Modo seleccionado actualmente"** cuando está activo
- [ ] **Textarea en "Nueva historia"** funcional
- [ ] **File input en "Remake" y "Segunda parte"** funcional
- [ ] **Botones "Elegir"** cambian de estado (primary vs secondary)

---

### 🌍 **3. SELECTOR DE IDIOMA**

- [ ] **4 tarjetas de idioma** (ES, EN, FR, DE)
- [ ] **Banderas emoji** correctas: 🇲🇽, 🇺🇸, 🇫🇷, 🇩🇪
- [ ] **Frases de ejemplo** correctas y completas
- [ ] **Badge "✓ ELEGIDO"** en idioma seleccionado
- [ ] **Hover effect** en tarjetas

---

### 📏 **4. SLIDER DE DURACIÓN**

- [ ] **Slider horizontal** funcional (10-180s)
- [ ] **Labels de puntos de control**: 10s, 30s, 60s, 90s, 120s, 150s, 180s
- [ ] **Valor actual** se muestra dinámicamente
- [ ] **Captura movimiento del mouse** correctamente

---

### 🧭 **5. SIDEBAR**

- [ ] **Stepper vertical** con 8 pasos
- [ ] **Paso actual** destacado (color primary)
- [ ] **Pasos anteriores** con check verde
- [ ] **Pasos futuros** en gris
- [ ] **Selector de sesiones** en la parte inferior
- [ ] **Dropdown** funciona para cargar sesiones existentes

---

### 🏷️ **6. BANNER DE PASO**

- [ ] **Banner superior** con título del paso actual
- [ ] **SVG animado** (pulso suave) a la izquierda
- [ ] **Fondo**: rgba(99, 102, 241, 0.08)
- [ ] **Border bottom**: 1px rgba(165, 180, 252, 0.15)

---

### 🔧 **7. CONSOLA DE NAVEGADOR**

Abrir DevTools (F12) y verificar:

- [ ] **Sin errores en consola** (ni Streamlit ni FastAPI)
- [ ] **Sin warnings** de imports o fetch
- [ ] **Requests API** exitosos (200 OK)

---

### 🎥 **8. CAPTURA DE SCREENSHOTS (si usas Playwright)**

Los screenshots se guardan en la raíz del proyecto:

- `compare_streamlit_full.png` - Página completa de Streamlit
- `compare_streamlit_hero.png` - Solo el hero de Streamlit
- `compare_fastapi_full.png` - Página completa de FastAPI
- `compare_fastapi_hero.png` - Solo el hero de FastAPI

**Comparar visualmente lado a lado:**
- Altura y posicionamiento del hero
- Densidad de partículas
- Velocidad de animación
- Colores y gradientes
- Espaciado y tipografía

---

## 🐛 PROBLEMAS COMUNES Y SOLUCIONES

### Canvas no se ve
- ✅ Verificar que `hero-particles.js` se importa correctamente
- ✅ Verificar que `HeroParticles` se instancia en `paso0-inicio.js`
- ✅ Verificar que el canvas tiene `position: absolute; inset: 0;`
- ✅ Verificar que `pointer-events: none;` está aplicado

### Partículas no se mueven
- ✅ Verificar en DevTools → Console si hay errores de JS
- ✅ Verificar que `requestAnimationFrame` está funcionando
- ✅ Verificar que `prefers-reduced-motion` NO está activo

### Mesh no se anima
- ✅ Verificar que `@keyframes meshShift` está definido
- ✅ Verificar que `animation: meshShift 14s...` está aplicado
- ✅ Verificar que `prefers-reduced-motion` NO está activo

### Glow no sigue el mouse
- ✅ Verificar que el event listener `pointermove` está registrado
- ✅ Verificar que las custom properties `--mx` y `--my` se actualizan
- ✅ Verificar que el `::after` pseudo-elemento tiene el `radial-gradient` correcto

---

## 📊 RESULTADO ESPERADO

**✅ ÉXITO**: Streamlit y FastAPI se ven **IDÉNTICOS** en:
- Partículas animadas (misma densidad, velocidad, color)
- Mesh de fondo (misma animación, timing)
- Glow del mouse (mismo tamaño, opacidad, transición)
- Tipografía y espaciado (mismos tamaños, colores, márgenes)
- Estructura general (mismo layout, mismo orden de elementos)

**❌ FALLO**: Si hay diferencias visuales notables, documentarlas y ajustar.
