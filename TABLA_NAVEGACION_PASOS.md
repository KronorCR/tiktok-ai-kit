# Tabla Comparativa: Navegación entre Pasos

**Fecha:** 2026-12-26  
**Objetivo:** Comparar navegación Streamlit vs FastAPI y proponer fixes

---

## Tabla Comparativa Completa

| Paso | Nombre | Streamlit (app_v2) | FastAPI (frontend/) | ¿Funciona? | Qué Falta |
|------|--------|-------------------|-------------------|-----------|-----------|
| **0** | Inicio | ✅ Botón "Continuar a Paso 1: Estilo →"<br>Deshabilitado hasta elegir modo+duración<br>Callback: `proyecto["paso_actual"] = "estilo"` | ✅ Implementado en paso0-inicio.js<br>Botón "Continuar a Paso 1: Estilo →" | ✅ Sí | Ninguno |
| **1** | Estilo | ✅ Botón "Continuar a Paso 2: Historia →"<br>Siempre habilitado<br>Callback: `proyecto["paso_actual"] = "historia"` | ✅ Implementado en paso1-estilo.js<br>Botón "Siguiente ➡" | ✅ Sí | Cambiar texto a "Continuar a Paso 2: Historia →" |
| **2** | Historia | ✅ Botón "Continuar a Paso 3: Desglose →"<br>Deshabilitado hasta elegir versión<br>Callback: `proyecto["paso_actual"] = "desglose"` | ✅ Implementado en paso2-versiones.js<br>Botón "Siguiente ➡" | ✅ Sí | Cambiar texto a "Continuar a Paso 3: Desglose →"<br>Deshabilitar si no hay versión elegida |
| **3** | Desglose | ✅ Botón "Continuar a Paso 4: Personajes →"<br>Deshabilitado con `validar_paso_completo(proyecto, "desglose")`<br>Callback: `_ir_a_paso(proyecto, "personajes")` | ✅ Implementado en paso3-desglose.js<br>Botón "Continuar a Paso 4: Personajes →"<br>❌ **SIN validación** | ❌ **NO** | Validar paso completo antes de habilitar<br>Mostrar mensaje "Falta X" cuando deshabilitado |
| **4** | Personajes | ✅ Botón "Continuar a Paso 5: Escenarios →"<br>Deshabilitado con `validar_paso_completo(proyecto, "personajes")`<br>Callback: `_ir_a_paso(proyecto, "escenarios")` | ✅ Implementado en paso4-personajes.js<br>Botón "Siguiente ➡" | ⚠️ **Parcial** | Cambiar texto a "Continuar a Paso 5: Escenarios →"<br>Validar paso completo (anchor >= 35 palabras) |
| **5** | Escenarios | ✅ Botón "Continuar a Paso 6: Animación →"<br>Deshabilitado con validación<br>Callback: `_ir_a_paso(proyecto, "animacion")` | ❌ No implementado | ❌ NO | Implementar paso5-escenarios.js |
| **6** | Animación | ✅ Botón "Continuar a Paso 7: Título y Portada →"<br>Deshabilitado con validación<br>Callback: `proyecto["paso_actual"] = "titulo_portada"` | ❌ No implementado | ❌ NO | Implementar paso6-animacion.js |
| **7** | Título/Portada | ✅ Botón "Continuar a Paso 8: Publicación →"<br>Deshabilitado con validación<br>Callback: `proyecto["paso_actual"] = "publicacion"` | ❌ No implementado | ❌ NO | Implementar paso7-titulo-portada.js |
| **8** | Publicación | ✅ No tiene botón "Continuar" (es el último paso) | ❌ No implementado | ❌ NO | Implementar paso8-publicacion.js |

---

## Botones "Atrás" / "⬅ Anterior"

### Streamlit

**NO tiene botones "Atrás" explícitos.** La navegación hacia atrás se hace:
1. Click en la barra de progreso superior (en un paso anterior)
2. Sidebar con lista de sesiones (volver a inicio)

### FastAPI

**Paso 4 tiene botón "⬅ Anterior"** que va a `window.mostrarPaso(3)`.

**Falta en pasos 0-3.**

---

## Funciones de Validación (Streamlit)

### `validar_paso_completo(proyecto, paso_id)`

**Ubicación:** `src/pipeline_utils.py`

**Lógica por paso:**

```python
def validar_paso_completo(proyecto: dict[str, Any], paso_id: str) -> bool:
    """Verifica si un paso tiene los datos mínimos para considerarse completo."""
    if paso_id == "inicio":
        return bool(proyecto.get("modo") and proyecto.get("duracion_s"))
    
    elif paso_id == "estilo":
        return bool(proyecto.get("estilo_id") or proyecto.get("estilo_custom_imagen"))
    
    elif paso_id == "historia":
        return bool(proyecto.get("version_elegida"))
    
    elif paso_id == "desglose":
        breakdown = proyecto.get("breakdown")
        return bool(breakdown and isinstance(breakdown, dict) and breakdown.get("scenes"))
    
    elif paso_id == "personajes":
        personajes = proyecto.get("personajes_completos")
        return bool(personajes and len(personajes) > 0)
    
    elif paso_id == "escenarios":
        escenarios = proyecto.get("escenarios")
        return bool(escenarios and len(escenarios) > 0)
    
    elif paso_id == "animacion":
        planos = proyecto.get("planos_con_prompts")
        return bool(planos and len(planos) > 0)
    
    elif paso_id == "titulo_portada":
        return bool(proyecto.get("titulo_elegido"))
    
    elif paso_id == "publicacion":
        return True  # Último paso, siempre completo
    
    return False
```

---

## Callback de Navegación (Streamlit)

### `_ir_a_paso(proyecto, destino)`

**Ubicación:** `src/ui/pasos_produccion.py` línea 95

```python
def _ir_a_paso(proyecto: dict[str, Any], destino: str) -> None:
    """Callback de transición limpia de paso antes del render."""
    proyecto["paso_actual"] = destino
    guardar_sesion_proyecto(proyecto)
```

**Uso:**
```python
st.button(
    "Continuar a Paso 4: Personajes →",
    type="primary",
    key=f"p3_btn_continuar_{sid}",
    disabled=not validar_paso_completo(proyecto, "desglose"),
    on_click=_ir_a_paso,
    args=(proyecto, "personajes"),
    use_container_width=True,
)
```

---

## Problema Reportado por Usuario

> "No hay forma de pasar del paso 3 al paso 4"

### Diagnosis

**Paso 3 (FastAPI) tiene el botón:**
```javascript
// frontend/js/pasos/paso3-desglose.js línea 540
btnContinuar.textContent = 'Continuar a Paso 4: Personajes →';
btnContinuar.addEventListener('click', async () => {
  this.proyecto.paso_actual = 'personajes';
  await updateSession(this.sessionId, { paso_actual: 'personajes' });
  setProject(this.proyecto);
  await window.mostrarPaso(4);
});
```

**Paso 4 (FastAPI) existe:**
```javascript
// frontend/js/pasos/paso4-personajes.js línea 1
class Paso4Personajes {
  constructor(container) { ... }
  render() { ... }
}
```

### Posibles Causas

1. ✅ **Botón existe** en paso3-desglose.js
2. ✅ **Paso 4 existe** en paso4-personajes.js
3. ❓ **`window.mostrarPaso(4)` no funciona** (posible bug en main.js)
4. ❓ **Botón deshabilitado** sin indicador visual
5. ❓ **Paso 4 no se registra** en el router principal

**Acción requerida:** Revisar `window.mostrarPaso()` en `frontend/js/main.js` para verificar que paso=4 esté mapeado correctamente.

---

## Propuesta de Navegación Uniforme

### Principios

1. **Texto consistente:** "Continuar a Paso X: Nombre →" en todos los pasos (igual que Streamlit)
2. **Deshabilitación inteligente:** Botón "Continuar" deshabilitado con mensaje "⚠️ Falta X" cuando no cumple validación
3. **Sin lógica de negocio en JS:** Validación en backend (`/api/session/validar-paso`) o reusar función de `src/pipeline_utils.py`
4. **Persistencia automática:** `updateSession()` antes de cambiar paso (ya implementado)
5. **Botón "⬅ Anterior" opcional:** No obligatorio (Streamlit no lo tiene), pero útil para UX

### Componente Propuesto: `BotonesNavegacion`

**Ubicación:** `frontend/js/components/botones-navegacion.js`

```javascript
export class BotonesNavegacion {
  constructor(pasoActual, proyecto) {
    this.pasoActual = pasoActual;
    this.proyecto = proyecto;
  }

  render() {
    const container = document.createElement('div');
    container.className = 'paso-navegacion';
    
    // Botón Atrás (opcional, solo si no es paso 0)
    if (this.pasoActual > 0) {
      const btnAtras = document.createElement('button');
      btnAtras.className = 'btn-paso btn-anterior';
      btnAtras.innerHTML = '⬅ Anterior';
      btnAtras.addEventListener('click', () => window.mostrarPaso(this.pasoActual - 1));
      container.appendChild(btnAtras);
    }
    
    // Botón Continuar (siempre, pero puede estar deshabilitado)
    if (this.pasoActual < 8) {
      const btnContinuar = this._crearBotonContinuar();
      container.appendChild(btnContinuar);
    }
    
    return container;
  }

  _crearBotonContinuar() {
    const pasos = [
      { id: 'inicio', nombre: 'Estilo', validacion: () => this.proyecto.modo && this.proyecto.duracion_s },
      { id: 'estilo', nombre: 'Historia', validacion: () => this.proyecto.estilo_id || this.proyecto.estilo_custom_imagen },
      { id: 'historia', nombre: 'Desglose', validacion: () => this.proyecto.version_elegida },
      { id: 'desglose', nombre: 'Personajes', validacion: () => this.proyecto.breakdown?.scenes?.length > 0 },
      { id: 'personajes', nombre: 'Escenarios', validacion: () => this.proyecto.personajes_completos?.length > 0 },
      { id: 'escenarios', nombre: 'Animación', validacion: () => this.proyecto.escenarios?.length > 0 },
      { id: 'animacion', nombre: 'Título y Portada', validacion: () => this.proyecto.planos_con_prompts?.length > 0 },
      { id: 'titulo_portada', nombre: 'Publicación', validacion: () => this.proyecto.titulo_elegido },
    ];
    
    const pasoInfo = pasos[this.pasoActual];
    const cumpleValidacion = pasoInfo.validacion();
    
    const btn = document.createElement('button');
    btn.className = `btn-paso btn-siguiente ${cumpleValidacion ? 'btn-primary' : ''}`;
    btn.textContent = `Continuar a Paso ${this.pasoActual + 2}: ${pasoInfo.nombre} →`;
    btn.disabled = !cumpleValidacion;
    
    if (!cumpleValidacion) {
      btn.title = this._mensajeFaltante();
    }
    
    btn.addEventListener('click', async () => {
      if (cumpleValidacion) {
        const siguientePasoId = pasos[this.pasoActual + 1]?.id;
        this.proyecto.paso_actual = siguientePasoId;
        await updateSession(this.proyecto.session_id, { paso_actual: siguientePasoId });
        setProject(this.proyecto);
        await window.mostrarPaso(this.pasoActual + 1);
      }
    });
    
    return btn;
  }

  _mensajeFaltante() {
    const mensajes = [
      'Elige un modo y duración objetivo',
      'Elige un estilo visual',
      'Elige una versión de historia',
      'Genera el desglose escena por escena',
      'Genera las fichas de personajes',
      'Genera los escenarios',
      'Genera los planos con prompts',
      'Elige un título',
    ];
    return `⚠️ ${mensajes[this.pasoActual]}`;
  }
}
```

### Uso en cada paso

```javascript
// En paso3-desglose.js
import { BotonesNavegacion } from '../components/botones-navegacion.js';

_renderContinuar() {
  const navegacion = new BotonesNavegacion(3, this.proyecto);
  this.container.appendChild(navegacion.render());
}
```

---

## Verificación con `webapp-testing`

**Script de prueba:** `scripts/testing/test_navegacion_pasos.py`

```python
from playwright.sync_api import sync_playwright

def test_navegacion_completa():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # 1. Ir a inicio
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        
        # 2. Paso 0: Elegir modo y duración
        page.click('button:has-text("Nueva historia")')
        page.click('button:has-text("72s")')
        
        # 3. Verificar botón Continuar habilitado
        btn_continuar = page.locator('button:has-text("Continuar a Paso 1")')
        assert not btn_continuar.is_disabled()
        
        # 4. Click en Continuar
        btn_continuar.click()
        page.wait_for_load_state('networkidle')
        
        # 5. Paso 1: Elegir estilo
        page.click('.estilo-card:first-child')
        page.click('button:has-text("Continuar a Paso 2")')
        page.wait_for_load_state('networkidle')
        
        # 6. Paso 2: Generar y elegir versión
        page.click('button:has-text("Generar 3 versiones")')
        page.wait_for_selector('.version-card', timeout=60000)
        page.click('.version-card:first-child button:has-text("Elegir")')
        page.click('button:has-text("Continuar a Paso 3")')
        page.wait_for_load_state('networkidle')
        
        # 7. Paso 3: Esperar desglose
        page.wait_for_selector('.escena-card', timeout=90000)
        
        # 8. Verificar botón Continuar a Paso 4
        btn_paso4 = page.locator('button:has-text("Continuar a Paso 4")')
        assert btn_paso4.is_visible()
        assert not btn_paso4.is_disabled()
        
        # 9. Click en Continuar a Paso 4
        btn_paso4.click()
        page.wait_for_load_state('networkidle')
        
        # 10. Verificar que estamos en Paso 4
        assert page.locator('h2:has-text("Paso 4: Personajes")').is_visible()
        
        # 11. Verificar navegación hacia atrás
        page.click('button:has-text("⬅ Anterior")')
        page.wait_for_load_state('networkidle')
        assert page.locator('h2:has-text("Paso 3: Desglose")').is_visible()
        
        browser.close()
        print("✅ Test navegación completa: PASSED")

if __name__ == "__main__":
    test_navegacion_completa()
```

---

## Resumen de Acciones Requeridas

### 1. Verificar `window.mostrarPaso(4)` funciona
- Revisar `frontend/js/main.js` 
- Asegurar que paso=4 está mapeado a `Paso4Personajes`

### 2. Implementar validación en botones Continuar
- Agregar `BotonesNavegacion` component
- Deshabilitar botón si no cumple validación
- Mostrar tooltip "⚠️ Falta X"

### 3. Unificar textos de botones
- "Continuar a Paso X: Nombre →" en todos los pasos
- Reemplazar "Siguiente ➡" genérico

### 4. Agregar botones "⬅ Anterior" opcionales
- En pasos 1-7 (opcional, mejora UX)
- No obligatorio (Streamlit no los tiene)

### 5. Test con Playwright
- Recorrer Paso 0 → Paso 4 completo
- Verificar navegación hacia adelante y atrás
- Verificar validaciones funcionan

---

**¿Listo para implementar?** Espero tu aprobación para proceder con los fixes.
