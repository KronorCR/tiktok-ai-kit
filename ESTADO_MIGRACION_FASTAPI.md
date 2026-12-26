# Estado de Migración: Streamlit → FastAPI

**Objetivo:** Replicar UI de `src/app_v2.py` EXACTAMENTE en FastAPI, manteniendo toda funcionalidad idéntica.

**Branch:** `feature/fastapi-v2`  
**Fecha:** 2026-12-26  

---

## ✅ COMPLETADO

### Infraestructura Base
- ✅ FastAPI backend (`backend/main.py`, routers)
- ✅ Frontend HTML/CSS/JS (`frontend/`)
- ✅ Sistema de sesiones (SQLite + JSON)
- ✅ Integración LLM orchestrator
- ✅ CSS tema Streamlit base (`styles.css` con variables)

### Paso 0: Inicio
**Cobertura:** ~85%

✅ Hero section con canvas particles (24 puntos animados)  
✅ Glow que sigue el mouse (CSS vars --mx, --my)  
✅ Grid 3 tarjetas modo (Nueva historia, Remake, Segunda parte)  
✅ Tarjeta Nueva historia:
  - Text area para idea
  - Botón "💡 Sugerir ideas" + render de 3 sugerencias
  - Botón "✨ Expandir idea → ficha" + loading modal
  - Render resumen ficha expandida
  - Botón "💾 Guardar cambios en ficha"
✅ Tarjeta Remake/Segunda parte:
  - File input para videos
  - Indicadores success/error de requisitos
  - Botón "Elegir X" (disabled sin video)
✅ Selector idioma 4 columnas (es-419, en-US, fr-FR, de-DE)  
✅ Slider duración HTML custom fluido  
✅ Botón "Continuar" con validación completa  
✅ Endpoints backend:
  - `/api/historia/generar-ideas`
  - `/api/historia/expandir-idea`
  - `/api/videos-disponibles`

❌ **Faltantes Paso 0:**
- Selectbox videos existentes (Remake/Segunda parte) - endpoint listo, falta frontend
- Formulario completo editable ficha expandida con expanders (tesis, hook, personajes, beats)
- Context box dinámico en slider duración
- Number input "ajuste fino" al lado del slider

---

## ⏳ EN PROGRESO

### Paso 1: Estilo
**Cobertura:** ~95%

✅ CSS completo (`paso1-estilo.css`)  
✅ Endpoint `/api/catalogo-estilos`  
✅ Loop categorías con grid 3x3  
✅ Tarjetas estilos con preview gradient  
✅ Modal "Ver estilo" con navegación anterior/siguiente  
✅ Chips `ideal_para`  
✅ Botón "Elegir estilo" actualiza proyecto  
✅ Tarjeta "Tu propio estilo" con file uploader  
✅ Text input notas custom  
✅ Preview imagen custom  
✅ Botón "Continuar a Paso 2"  

❌ **Faltantes Paso 1:**
- Cargar imágenes reales de preview desde disco (actualmente placeholder gradient)
- Upload real imagen custom al backend (actualmente URL.createObjectURL local)  

---

## ⏸️ PENDIENTE

### Paso 2: Historia
**Cobertura:** 0%

- Tab Ollama / Tab Gemini
- Grid 2x2 versiones generadas
- Botón "✏️ Crear mi historia"
- Botón "🔄 Generar otras 3 versiones"
- Modal de elección de versión
- Botón "Continuar a Paso 3"

### Paso 3: Desglose
**Cobertura:** ~40%

✅ CSS base (`paso3-desglose.css`)  
❌ Tabla st.dataframe replica  
❌ Campos editables inline  
❌ Tabs "Desglose" / "JSON Crudo"  
❌ Botón "Guardar cambios"  
❌ Botón "Continuar a Paso 4"  

### Paso 4: Personajes
**Cobertura:** ~40%

✅ CSS base (`paso4-personajes.css`)  
❌ Expanders por personaje  
❌ Fichas personaje con imagen placeholder  
❌ Ancla "Consistencia visual"  
❌ Prompt visual completo  
❌ Botón "Continuar a Paso 5"  

---

## 📊 Métricas Globales

| Paso | CSS | JS | Backend | Cobertura |
|------|-----|----|---------|-----------| 
| 0 - Inicio | ✅ 100% | ✅ 85% | ✅ 90% | **85%** |
| 1 - Estilo | ✅ 100% | ✅ 95% | ✅ 100% | **95%** |
| 2 - Historia | ✅ 100% | ❌ 0% | ✅ 80% | **30%** |
| 3 - Desglose | ✅ 100% | ❌ 20% | ✅ 70% | **50%** |
| 4 - Personajes | ✅ 100% | ❌ 20% | ✅ 80% | **50%** |

**Promedio Pasos 0-4:** ~62%

---

## 🎯 Próximos Pasos (en orden)

1. **Completar Paso 0** (faltantes menores)
   - Selectbox videos existentes
   - Form completo ficha expandida
   - Ajustes slider

2. **Implementar Paso 1 completo**
   - Loop categorías
   - Tarjetas estilos
   - Modal ver estilo
   - Tarjeta custom

3. **Implementar Paso 2 completo**
   - Tabs Ollama/Gemini
   - Grid versiones
   - Modals

4. **Revisar y ajustar Paso 3**
   - Tabla editable
   - Tabs JSON

5. **Revisar y ajustar Paso 4**
   - Expanders
   - Fichas personaje

---

## 📝 Notas Técnicas

### Diferencias conocidas Streamlit vs FastAPI
- **Reruns:** Streamlit usa `st.rerun()`, FastAPI usa `render()` manual
- **State:** Streamlit usa `st.session_state`, FastAPI usa `proyecto` object + API
- **Modals:** Streamlit usa `@st.dialog`, FastAPI usa divs con z-index
- **File upload:** Streamlit maneja automático, FastAPI requiere endpoint dedicado
- **Progress bars:** Streamlit streaming, FastAPI necesita WebSocket o polling

### Commits importantes
- `c75d90e` - Hero particles canvas
- `1ca7dde` - Botón sugerir ideas
- `1ac2298` - Botón expandir idea
- `e7459ab` - Endpoint videos disponibles
- `eda4a0e` - **Paso 1 Estilo completo** ⭐
- `97fefe7` - CSS Paso 0 completo
- `b1f2b6f` - Refactor CSS Pasos 1-4

---

## 🔗 Referencias

- Código Streamlit: `src/app_v2.py`, `src/ui/pasos_inicio.py`, `src/ui/pasos_produccion.py`
- Tema CSS: `src/ui/theme.py`
- Backend API: `src/session_store.py`, `src/historia.py`, `src/pasos_llm.py`
- Frontend: `frontend/js/pasos/`, `frontend/css/`
- Plan original: `FASE_4_PLAN_DETALLADO.md`

---

**Última actualización:** Paso 0 al 85%, Paso 1 al 95% ✅ COMPLETADO. Promedio Pasos 0-4: 62%. Siguiente: Paso 2 (Historia).
