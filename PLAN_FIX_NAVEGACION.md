# Plan de Acción: Fix Navegación entre Pasos

**Fecha:** 2026-12-26  
**Skills usadas:** `systematic-debugging`, `webapp-testing`, `ui-ux-pro-max`  
**Problema:** "No hay forma de pasar del paso 3 al paso 4"

---

## Phase 1: Root Cause Investigation (Completado ✅)

### Diagnosis

**Archivo:** `frontend/js/app.js` línea 193

**Código actual (INCORRECTO):**
```javascript
case 4:
  // Cargar Paso 4 (Personajes)
  if (!window.paso4Cargado) {
    await import('./pasos/paso4-personajes.js');  // ❌ Solo importa
    window.paso4Cargado = true;
  }
  break;
```

**Código esperado (CORRECTO):**
```javascript
case 3:
  if (!window.paso3Cargado) {
    const { Paso3Desglose } = await import(`./pasos/paso3-desglose.js?v=${timestamp}`);
    const paso3Container = document.getElementById('paso3-contenido');
    const paso3 = new Paso3Desglose(paso3Container);  // ✅ Instancia y renderiza
    await paso3.render();
    window.paso3Cargado = true;
  }
  break;
```

**Root Cause:** El caso 4 **importa** el módulo pero **NO instancia** la clase `Paso4Personajes`, por lo tanto el contenedor `#paso4-contenido` permanece vacío.

**Evidencia:**
1. ✅ Botón "Continuar a Paso 4" existe en paso3-desglose.js
2. ✅ Archivo paso4-personajes.js existe y exporta `Paso4Personajes`
3. ✅ Container `#paso4-contenido` existe en index.html
4. ❌ **app.js NO instancia ni renderiza Paso4Personajes**

---

## Phase 2: Pattern Analysis (Guías UX aplicables)

### UX Guideline #1: Progress Indicators (Severity: Medium)

**Fuente:** skill::ui-ux-pro-max → ux-guidelines.csv

**Do:** Step indicators or progress bar  
**Don't:** No indication of progress

**Aplicación:**
- ✅ **Ya implementado:** Barra de progreso superior muestra "Paso 4: Personajes"
- ✅ **Ya implementado:** Banner de paso renderiza el nombre actual
- ⚠️ **Falta:** Mostrar "Paso X de 9" en cada paso

### UX Guideline #2: Keyboard Navigation (Severity: High)

**Do:** Keep tab order aligned with visual order and test every action without a pointer  
**Don't:** Keyboard traps or illogical tab order

**Aplicación:**
- ⚠️ **Falta verificar:** Botones "Continuar" accesibles con Tab
- ⚠️ **Falta verificar:** Enter funciona en botón focused

### UX Guideline #3: Back Button Behavior (Severity: High)

**Do:** Preserve navigation history properly  
**Don't:** Break browser/app back button behavior

**Aplicación:**
- ⚠️ **Falta implementar:** `history.pushState()` al cambiar de paso
- ⚠️ **Falta implementar:** Listener `popstate` para navegación con botón back del navegador

---

## Phase 3: Hypothesis and Testing (Plan de Fixes)

### Fix 1: Instanciar Paso4Personajes en app.js (CRÍTICO)

**Hipótesis:** Si instanciamos `Paso4Personajes` igual que los otros pasos, el paso 4 se renderizará correctamente.

**Cambio mínimo:**
```javascript
case 4:
  // Cargar Paso 4 (Personajes)
  if (!window.paso4Cargado) {
    const timestamp = Date.now();
    const { Paso4Personajes } = await import(`./pasos/paso4-personajes.js?v=${timestamp}`);
    const paso4Container = document.getElementById('paso4-contenido');
    const paso4 = new Paso4Personajes(paso4Container);
    await paso4.render();
    window.paso4Cargado = true;
  }
  break;
```

**Test:**
1. Click "Continuar a Paso 4" desde Paso 3
2. Verificar que `#paso4-contenido` tiene contenido HTML
3. Verificar que se muestra "🎭 Paso 4: Biblia de Personajes"

**Riesgo:** Bajo (patrón ya probado en pasos 1, 2, 3)

---

### Fix 2: Verificar export correcto en paso4-personajes.js

**Hipótesis:** Si `Paso4Personajes` no se exporta correctamente, el import fallará silenciosamente.

**Verificación:**
```javascript
// Al final de paso4-personajes.js debe tener:
export { Paso4Personajes };
// O:
export default Paso4Personajes;
```

**Test:**
```javascript
// En consola del navegador:
const module = await import('./js/pasos/paso4-personajes.js');
console.log(module); // Debe mostrar { Paso4Personajes: class }
```

**Riesgo:** Bajo (ya revisado manualmente, usa `window.Paso4Personajes` como export)

---

### Fix 3: Agregar validación de pasos completos (MEJORA UX)

**Hipótesis:** Si deshabilitamos el botón "Continuar" cuando el paso no está completo y mostramos mensaje "⚠️ Falta X", el usuario entenderá por qué no puede avanzar.

**Implementación:**

**Opción A (Rápida): Validación en cliente (JavaScript)**
```javascript
// En cada _renderContinuar()
const pasoCompleto = this._validarPasoCompleto();
btnContinuar.disabled = !pasoCompleto;
if (!pasoCompleto) {
  btnContinuar.title = this._mensajeFaltante();
}
```

**Opción B (Correcta): Validación en backend**
```javascript
// Endpoint: GET /api/session/validar-paso?paso_id=desglose
const response = await fetch(`/api/session/validar-paso?paso_id=${pasoId}`);
const { completo, mensaje } = await response.json();
btnContinuar.disabled = !completo;
```

**Recomendación:** **Opción A** (rápida) para este fix. Opción B requiere endpoint nuevo en backend.

**Validaciones por paso (réplica de `src/pipeline_utils.py::validar_paso_completo`):**
```javascript
_validarPasoCompleto() {
  const pasoId = this.pasoActual;
  const proyecto = this.proyecto;
  
  switch(pasoId) {
    case 'inicio':
      return !!(proyecto.modo && proyecto.duracion_s);
    
    case 'estilo':
      return !!(proyecto.estilo_id || proyecto.estilo_custom_imagen);
    
    case 'historia':
      return !!proyecto.version_elegida;
    
    case 'desglose':
      return !!(proyecto.breakdown?.scenes?.length > 0);
    
    case 'personajes':
      return !!(proyecto.personajes_completos?.length > 0);
    
    case 'escenarios':
      return !!(proyecto.escenarios?.length > 0);
    
    case 'animacion':
      return !!(proyecto.planos_con_prompts?.length > 0);
    
    case 'titulo_portada':
      return !!proyecto.titulo_elegido;
    
    case 'publicacion':
      return true; // Último paso
    
    default:
      return false;
  }
}

_mensajeFaltante() {
  const mensajes = {
    'inicio': 'Elige un modo y duración objetivo',
    'estilo': 'Elige un estilo visual',
    'historia': 'Elige una versión de historia',
    'desglose': 'Genera el desglose escena por escena',
    'personajes': 'Genera las fichas de personajes',
    'escenarios': 'Genera los escenarios',
    'animacion': 'Genera los planos con prompts',
    'titulo_portada': 'Elige un título',
  };
  return `⚠️ ${mensajes[this.pasoActual] || 'Completa este paso primero'}`;
}
```

**Test:**
1. Ir a Paso 3 sin haber generado desglose
2. Verificar que botón "Continuar" está deshabilitado
3. Hover sobre botón → ver tooltip "⚠️ Genera el desglose escena por escena"
4. Generar desglose
5. Verificar que botón se habilita automáticamente

**Riesgo:** Bajo (lógica simple, ya probada en Streamlit)

---

### Fix 4: Agregar navegación con history API (MEJORA UX)

**Hipótesis:** Si usamos `history.pushState()` al cambiar de paso, el botón "Atrás" del navegador funcionará correctamente.

**Implementación:**
```javascript
// En window.mostrarPaso()
async function mostrarPaso(numeroPaso) {
  // ... código actual ...
  
  // Actualizar URL sin recargar página
  const url = new URL(window.location);
  url.searchParams.set('paso', numeroPaso);
  history.pushState({ paso: numeroPaso }, '', url);
  
  // ... resto del código ...
}

// Listener ya existe en app.js línea 253:
window.addEventListener('popstate', async () => {
  const urlParams = new URLSearchParams(window.location.search);
  const nuevoPaso = parseInt(urlParams.get('paso') || '0');
  await mostrarPaso(nuevoPaso);
});
```

**Test:**
1. Navegar Paso 0 → Paso 1 → Paso 2
2. Click botón "Atrás" del navegador
3. Verificar que vuelve a Paso 1 (no recarga página)
4. Click botón "Adelante" del navegador
5. Verificar que va a Paso 2

**Riesgo:** Bajo (patrón estándar SPA)

---

## Phase 4: Implementation (Orden de ejecución)

### Orden recomendado (de mayor a menor impacto)

| # | Fix | Impacto | Esfuerzo | Prioridad | Riesgo |
|---|-----|---------|----------|-----------|--------|
| **1** | Instanciar Paso4Personajes | 🔴 CRÍTICO | 5 min | P0 | Bajo |
| **2** | Verificar export correcto | 🟡 Medio | 2 min | P1 | Bajo |
| **3** | Validación pasos completos | 🟢 Mejora | 30 min | P2 | Bajo |
| **4** | History API navegación | 🟢 Mejora | 15 min | P3 | Bajo |

### Implementación por fases

#### Fase 1: Fix Crítico (Fix 1 + 2) — 7 minutos

**Objetivo:** Que el Paso 4 se renderice correctamente.

**Archivos a modificar:**
1. `frontend/js/app.js` — Agregar instanciación de Paso4Personajes
2. `frontend/js/pasos/paso4-personajes.js` — Verificar/agregar export

**Validación:**
- ✅ Click "Continuar a Paso 4" funciona
- ✅ Se muestra contenido del Paso 4
- ✅ No hay errores en consola

#### Fase 2: Mejoras UX (Fix 3) — 30 minutos

**Objetivo:** Deshabilitar botones "Continuar" cuando el paso no está completo.

**Archivos a modificar:**
1. `frontend/js/pasos/paso0-inicio.js` — Agregar validación
2. `frontend/js/pasos/paso1-estilo.js` — Agregar validación
3. `frontend/js/pasos/paso2-versiones.js` — Agregar validación
4. `frontend/js/pasos/paso3-desglose.js` — Agregar validación
5. `frontend/js/pasos/paso4-personajes.js` — Agregar validación

**Validación:**
- ✅ Botones deshabilitados muestran tooltip "⚠️ Falta X"
- ✅ Botones se habilitan automáticamente al completar paso
- ✅ No se puede avanzar sin completar paso

#### Fase 3: Historia del navegador (Fix 4) — 15 minutos

**Objetivo:** Botón "Atrás" del navegador funciona correctamente.

**Archivos a modificar:**
1. `frontend/js/app.js` — Agregar `history.pushState()` en `mostrarPaso()`

**Validación:**
- ✅ Botón "Atrás" del navegador funciona
- ✅ URL cambia al navegar (`?paso=0`, `?paso=1`, etc.)
- ✅ No se recarga página al usar botones del navegador

---

## Phase 5: Testing con Playwright

### Script de test: `scripts/testing/test_navegacion_completa.py`

```python
"""
Test de navegación completa Paso 0 → Paso 4
Verifica que el fix de navegación funcione end-to-end
"""
from playwright.sync_api import sync_playwright
import sys

def test_navegacion_paso_0_a_4():
    """Test completo de navegación desde Paso 0 hasta Paso 4"""
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # headless=False para ver el test
        page = browser.new_page()
        
        try:
            print("🧪 Test: Navegación Paso 0 → Paso 4")
            print("=" * 60)
            
            # 1. Ir a inicio
            print("\n1️⃣ Cargando aplicación...")
            page.goto('http://localhost:8000')
            page.wait_for_load_state('networkidle')
            assert page.locator('h1:has-text("TikTok AI Kit")').is_visible()
            print("   ✅ Aplicación cargada")
            
            # 2. Paso 0: Elegir modo y duración
            print("\n2️⃣ Paso 0: Elegir modo y duración...")
            page.click('button:has-text("Nueva historia")')
            page.click('button:has-text("72s")')
            print("   ✅ Modo y duración seleccionados")
            
            # 3. Verificar botón Continuar habilitado
            btn_continuar_p0 = page.locator('button:has-text("Continuar a Paso 1")')
            assert btn_continuar_p0.is_visible()
            assert not btn_continuar_p0.is_disabled()
            print("   ✅ Botón Continuar habilitado")
            
            # 4. Ir a Paso 1
            print("\n3️⃣ Navegando a Paso 1...")
            btn_continuar_p0.click()
            page.wait_for_load_state('networkidle')
            assert page.locator('h2:has-text("Paso 1")').is_visible()
            print("   ✅ Paso 1 cargado")
            
            # 5. Paso 1: Elegir estilo
            print("\n4️⃣ Paso 1: Elegir estilo...")
            page.wait_for_selector('.estilo-card', timeout=5000)
            page.click('.estilo-card:first-child')
            page.click('button:has-text("Continuar a Paso 2")')
            page.wait_for_load_state('networkidle')
            print("   ✅ Estilo seleccionado, navegado a Paso 2")
            
            # 6. Paso 2: Generar versiones
            print("\n5️⃣ Paso 2: Generando versiones...")
            assert page.locator('h2:has-text("Paso 2")').is_visible()
            page.click('button:has-text("Generar")')
            page.wait_for_selector('.version-card', timeout=90000)
            print("   ✅ Versiones generadas")
            
            # 7. Elegir versión
            print("\n6️⃣ Eligiendo versión...")
            page.click('.version-card:first-child button:has-text("Elegir")')
            page.wait_for_timeout(1000)
            
            # 8. Verificar botón Continuar habilitado
            btn_continuar_p2 = page.locator('button:has-text("Continuar a Paso 3")')
            assert btn_continuar_p2.is_visible()
            assert not btn_continuar_p2.is_disabled()
            print("   ✅ Versión elegida, botón Continuar habilitado")
            
            # 9. Ir a Paso 3
            print("\n7️⃣ Navegando a Paso 3...")
            btn_continuar_p2.click()
            page.wait_for_load_state('networkidle')
            assert page.locator('h2:has-text("Paso 3")').is_visible()
            print("   ✅ Paso 3 cargado")
            
            # 10. Esperar desglose (puede tardar 30-60s)
            print("\n8️⃣ Esperando generación de desglose...")
            page.wait_for_selector('.escena-card', timeout=90000)
            print("   ✅ Desglose generado")
            
            # 11. Verificar botón Continuar a Paso 4 visible y habilitado
            print("\n9️⃣ Verificando botón Continuar a Paso 4...")
            btn_continuar_p3 = page.locator('button:has-text("Continuar a Paso 4")')
            assert btn_continuar_p3.is_visible(), "❌ Botón Continuar a Paso 4 no visible"
            assert not btn_continuar_p3.is_disabled(), "❌ Botón Continuar a Paso 4 deshabilitado"
            print("   ✅ Botón Continuar a Paso 4 visible y habilitado")
            
            # 12. Click en Continuar a Paso 4 (TEST CRÍTICO)
            print("\n🔟 🔴 TEST CRÍTICO: Click Continuar a Paso 4...")
            btn_continuar_p3.click()
            page.wait_for_load_state('networkidle')
            
            # 13. Verificar que estamos en Paso 4 (DEBE FUNCIONAR DESPUÉS DEL FIX)
            print("\n1️⃣1️⃣ Verificando que estamos en Paso 4...")
            paso4_heading = page.locator('h2:has-text("Paso 4")')
            assert paso4_heading.is_visible(), "❌ FALLO: No se cargó Paso 4"
            print("   ✅ Paso 4 cargado correctamente")
            
            # 14. Verificar contenido del Paso 4
            print("\n1️⃣2️⃣ Verificando contenido de Paso 4...")
            assert page.locator('text=Biblia de Personajes').is_visible()
            print("   ✅ Contenido de Paso 4 visible")
            
            # 15. Test navegación hacia atrás (opcional)
            print("\n1️⃣3️⃣ Test navegación hacia atrás...")
            btn_anterior = page.locator('button:has-text("⬅ Anterior")')
            if btn_anterior.is_visible():
                btn_anterior.click()
                page.wait_for_load_state('networkidle')
                assert page.locator('h2:has-text("Paso 3")').is_visible()
                print("   ✅ Navegación hacia atrás funciona")
            else:
                print("   ⚠️  Botón Anterior no implementado (opcional)")
            
            print("\n" + "=" * 60)
            print("✅ ✅ ✅ TEST COMPLETO: PASSED")
            print("=" * 60)
            
            browser.close()
            return True
            
        except AssertionError as e:
            print(f"\n❌ ❌ ❌ TEST FALLÓ: {e}")
            page.screenshot(path='test_navegacion_fallo.png')
            print("📸 Screenshot guardado: test_navegacion_fallo.png")
            browser.close()
            return False
        
        except Exception as e:
            print(f"\n❌ ❌ ❌ ERROR INESPERADO: {e}")
            page.screenshot(path='test_navegacion_error.png')
            print("📸 Screenshot guardado: test_navegacion_error.png")
            browser.close()
            return False


if __name__ == "__main__":
    # Verificar que servidor esté corriendo
    print("🔍 Verificando que servidor FastAPI esté corriendo...")
    import requests
    try:
        response = requests.get('http://localhost:8000', timeout=3)
        print("✅ Servidor FastAPI está corriendo\n")
    except:
        print("❌ ERROR: Servidor FastAPI NO está corriendo")
        print("   Ejecuta: .\\.\\.venv\\Scripts\\uvicorn backend.main:app --reload --port 8000")
        sys.exit(1)
    
    # Ejecutar test
    success = test_navegacion_paso_0_a_4()
    sys.exit(0 if success else 1)
```

**Ejecución:**
```powershell
# Terminal 1: Servidor FastAPI (debe estar corriendo)
.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000

# Terminal 2: Ejecutar test
.\.venv\Scripts\python scripts/testing/test_navegacion_completa.py
```

**Expected output:**
```
🧪 Test: Navegación Paso 0 → Paso 4
============================================================

1️⃣ Cargando aplicación...
   ✅ Aplicación cargada

2️⃣ Paso 0: Elegir modo y duración...
   ✅ Modo y duración seleccionados
   ✅ Botón Continuar habilitado

...

1️⃣1️⃣ Verificando que estamos en Paso 4...
   ✅ Paso 4 cargado correctamente

============================================================
✅ ✅ ✅ TEST COMPLETO: PASSED
============================================================
```

---

## Resumen del Plan

### ¿Qué voy a hacer?

1. **Fix crítico (7 min):**
   - Corregir `app.js` para instanciar `Paso4Personajes`
   - Verificar export en `paso4-personajes.js`

2. **Mejoras UX (30 min):**
   - Agregar validación de pasos completos
   - Deshabilitar botones "Continuar" con tooltip "⚠️ Falta X"

3. **Test Playwright (crear script + ejecutar = 20 min):**
   - Script automatizado Paso 0 → Paso 4
   - Verificar navegación hacia adelante y atrás
   - Screenshot si falla

**Tiempo total estimado:** ~60 minutos

**Commits:**
1. Commit 1: "fix: Instanciar Paso4Personajes correctamente en app.js"
2. Commit 2: "feat: Agregar validación pasos completos con tooltips"
3. Commit 3: "test: Script Playwright navegación completa Paso 0-4"

### ¿Por qué este orden?

**Systematic Debugging Phase 4:**
> "Create Failing Test Case → Implement Single Fix → Verify Fix"

1. **Fix crítico primero:** Soluciona el problema reportado inmediatamente
2. **Mejoras UX segundo:** Previene futuros reportes de "no puedo avanzar"
3. **Test automatizado último:** Previene regresiones en el futuro

### ¿Skills aplicadas?

- ✅ **systematic-debugging:** Phase 1 (Root Cause) + Phase 4 (Single Fix)
- ✅ **webapp-testing:** Script Playwright con reconnaissance-then-action pattern
- ✅ **ui-ux-pro-max:** Guías de Progress Indicators + Keyboard Navigation + Back Button

---

**¿Apruebas el plan?** Confirma y procedo con la implementación.
