# Errores Cometidos en FASE 2 - Lecciones Aprendidas

**Fecha:** 25 diciembre 2026  
**Contexto:** Migración FastAPI - Frontend Paso 0 con slider fluido  
**Duración del problema:** ~2 horas, 100+ iteraciones

---

## ❌ ERROR 1: Validación Pydantic cacheada en memoria

### Qué pasó:
- Modifiqué `backend/models/schemas.py` para aceptar `modo: Optional` y `idioma: max_length=10`
- El servidor seguía rechazando con HTTP 422 usando las validaciones VIEJAS (`max_length=5`, `modo` obligatorio)
- Reiniciar uvicorn con `--reload` NO recargaba el schema

### Por qué falló:
- **FastAPI cachea los schemas de Pydantic al importar el módulo**
- Python cachea los módulos importados en memoria
- `--reload` detecta cambios de archivos pero **NO fuerza re-import de módulos ya cargados**
- Los archivos `.pyc` compilados mantenían el código viejo

### Solución que funcionó:
1. **Matar TODOS los procesos Python** (no solo Ctrl+C)
   ```powershell
   Get-Process | Where-Object { $_.ProcessName -eq "python" } | Stop-Process -Force
   ```

2. **Eliminar completamente los schemas de Pydantic del endpoint**
   ```python
   # ANTES (NO FUNCIONA con cambios en schema)
   @router.post("/session/create")
   async def create_session(request: SessionCreateRequest):
   
   # DESPUÉS (SÍ FUNCIONA)
   @router.post("/session/create")
   async def create_session(request: Request):
       payload = await request.json()
   ```

3. **Eliminar caché de Python**
   ```powershell
   Get-ChildItem -Path backend -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
   ```

### Lección:
**NUNCA usar Pydantic models para request bodies si necesitas flexibilidad. Usar `Request.json()` directamente.**

---

## ❌ ERROR 2: Endpoints duplicados en la misma ruta

### Qué pasó:
- Creé un endpoint temporal `create_session_new` en la misma ruta `/session/create`
- Ambos endpoints coexistían en el código
- FastAPI usaba el SEGUNDO declarado, que tenía el código viejo

### Por qué falló:
- FastAPI **sobrescribe** rutas duplicadas sin advertencia
- El router registra la ÚLTIMA función declarada para cada ruta

### Solución:
Eliminar completamente el endpoint viejo antes de crear uno nuevo

### Lección:
**NUNCA tener dos funciones decoradas con `@router.METHOD("/misma/ruta")`. Siempre eliminar la vieja primero.**

---

## ❌ ERROR 3: Constructor esperaba string pero recibía elemento DOM

### Qué pasó:
```javascript
// paso0-inicio.js (línea 325)
const sliderContainer = document.createElement('div');
this.slider = new SliderDuracion(sliderContainer, duracionActual, ...);

// slider-duracion.js (línea 8)
constructor(containerId, ...) {
    this.container = document.getElementById(containerId);  // ❌ containerId es un ELEMENTO, no un ID
}
```

Resultado: `this.container = null` → `Cannot set properties of null (setting 'innerHTML')`

### Solución:
```javascript
constructor(containerOrId, ...) {
    if (typeof containerOrId === 'string') {
        this.container = document.getElementById(containerOrId);
    } else {
        this.container = containerOrId;  // ✅ Aceptar elemento directamente
    }
}
```

### Lección:
**SIEMPRE validar el tipo de parámetro si puede recibir string O elemento DOM.**

---

## ❌ ERROR 4: Event listeners buscando elementos globalmente en lugar de en el container

### Qué pasó:
```javascript
attachListeners() {
    const slider = document.getElementById('durationSlider');  // ❌ Busca GLOBALMENTE
    // ...
}
```

Si hay múltiples sliders en la página, todos los listeners apuntan al PRIMERO encontrado.

### Solución:
```javascript
attachListeners() {
    const slider = this.container.querySelector('#durationSlider');  // ✅ Busca DENTRO del container
    // ...
}
```

### Lección:
**SIEMPRE usar `container.querySelector()` en componentes reutilizables, NUNCA `document.getElementById()`.**

---

## ❌ ERROR 5: `attachListeners()` llamado ANTES de que el HTML esté en el DOM

### Qué pasó:
```javascript
constructor() {
    this.render();           // ✅ innerHTML = '...'
    this.attachListeners();  // ❌ querySelector('#durationSlider') retorna null
}
```

El HTML se asigna con `innerHTML` pero **el navegador no ha procesado el DOM aún**.

### Por qué falló:
`innerHTML` es **síncrono** pero el navegador actualiza el DOM en el siguiente **event loop tick**.

### Solución:
```javascript
constructor() {
    this.render();
    
    setTimeout(() => {
        this.attachListeners();  // ✅ Ejecutar DESPUÉS del event loop
    }, 0);
}
```

### Lección:
**SIEMPRE usar `setTimeout(() => {...}, 0)` después de `innerHTML` si necesitas acceder a los nuevos elementos inmediatamente.**

---

## ❌ ERROR 6: Caracteres UTF-8 corruptos (Duraci�n, encontr�)

### Qué pasó:
Al guardar archivos con PowerShell's `Set-Content`, algunos caracteres especiales se corrompen:
- `Duración` → `Duraci�n`
- `clásica` → `cl�sica`

### Por qué falló:
`Set-Content` usa encoding por defecto del sistema (Windows-1252), no UTF-8.

### Solución:
```powershell
# ❌ MAL
$content | Set-Content file.js

# ✅ BIEN
$content | Set-Content file.js -Encoding UTF8 -NoNewline

# ✅ MEJOR (sin BOM)
[System.IO.File]::WriteAllText("$PWD\file.js", $content, [System.Text.UTF8Encoding]::new($false))
```

### Lección:
**SIEMPRE especificar `-Encoding UTF8` en PowerShell al escribir archivos de código.**

---

## ❌ ERROR 7: Template literals con sintaxis incorrecta

### Qué pasó:
```javascript
// ❌ Usé `` en lugar de backticks reales
this.container.innerHTML = ``<div>`` + variable + ``</div>``;
```

Resultado: `SyntaxError: Invalid regular expression: missing /`

### Solución:
```javascript
// ✅ Template literals correctos
this.container.innerHTML = `<div>${variable}</div>`;
```

### Lección:
**NUNCA concatenar strings manualmente. SIEMPRE usar template literals `` `${var}` `` en JavaScript moderno.**

---

## ❌ ERROR 8: No verificar que el navegador cargue versiones actualizadas (caché 304)

### Qué pasó:
Logs de uvicorn mostraban:
```
INFO: GET /js/slider-duracion.js HTTP/1.1 304 Not Modified
```

El navegador usaba la versión cacheada del archivo viejo.

### Solución:
1. **Hard refresh**: `Ctrl+Shift+R` (Chrome/Edge) o `Ctrl+F5`
2. **Limpiar caché del navegador**: `Ctrl+Shift+Delete`
3. **Verificar en Network tab (F12)** que el archivo tenga Status `200` y no `304`

### Lección:
**SIEMPRE hacer hard refresh después de cambios en archivos JS/CSS. Verificar en DevTools que se cargó la nueva versión.**

---

## ❌ ERROR 9: Probar código sin logs de debug cuando algo no funciona

### Qué pasó:
El slider no actualizaba valores visuales pero no había forma de saber POR QUÉ.

### Solución:
Añadir logs inmediatamente:
```javascript
attachListeners() {
    const slider = this.container.querySelector('#durationSlider');
    console.log('Slider encontrado:', slider);  // ✅ Verificar que existe
    
    slider.addEventListener('input', (e) => {
        console.log('input event:', e.target.value);  // ✅ Verificar que se dispara
        // ...
    });
}
```

### Lección:
**Al primer síntoma de que "no funciona", añadir `console.log()` INMEDIATAMENTE para diagnosticar.**

---

## ❌ ERROR 10: Cambiar código sin verificar sintaxis primero

### Qué pasó:
Hice múltiples cambios (reemplazos con regex en PowerShell) sin verificar que el archivo compilara.

### Solución:
Después de CADA cambio:
```powershell
.\.venv\Scripts\python -m py_compile backend/file.py
# o para JS (si Node.js instalado):
node --check frontend/file.js
```

### Lección:
**SIEMPRE verificar sintaxis después de modificaciones automáticas (regex, scripts).**

---

## ✅ CHECKLIST PARA EVITAR ESTOS ERRORES

### Antes de hacer cambios en backend:
- [ ] ¿El endpoint usa Pydantic? → Considerar `Request.json()` directamente
- [ ] ¿Hay endpoints duplicados en la misma ruta? → Eliminar el viejo primero
- [ ] ¿Necesito cambiar un schema? → Mejor crear endpoint nuevo sin Pydantic

### Después de cambios en backend:
- [ ] Matar todos los procesos Python: `Get-Process | Where { $_.ProcessName -eq "python" } | Stop-Process -Force`
- [ ] Limpiar `__pycache__`: `Get-ChildItem -Recurse -Filter __pycache__ | Remove-Item -Recurse -Force`
- [ ] Verificar sintaxis: `.\.venv\Scripts\python -m py_compile archivo.py`
- [ ] Probar endpoint directo con PowerShell antes de probar desde frontend

### Antes de escribir componentes JavaScript:
- [ ] Constructor debe aceptar elemento DOM O string ID
- [ ] Usar `container.querySelector()` NUNCA `document.getElementById()`
- [ ] Llamar `attachListeners()` DESPUÉS de `render()` con `setTimeout(() => {...}, 0)`
- [ ] Añadir `console.log()` en constructor y `attachListeners()` para debug

### Después de cambios en frontend:
- [ ] Guardar con encoding UTF-8: `Set-Content -Encoding UTF8`
- [ ] Hard refresh en navegador: `Ctrl+Shift+R`
- [ ] Verificar en Network tab (F12) que Status sea `200` no `304`
- [ ] Revisar Console (F12) para errores JavaScript
- [ ] Probar funcionalidad inmediatamente

### Al debuggear "no funciona":
1. **Abrir Console (F12)** PRIMERO
2. **Buscar errores rojos**
3. **Añadir `console.log()`** en puntos clave
4. **Probar manualmente** en console: `document.querySelector('#elemento')`
5. **NO asumir** nada, **VERIFICAR** todo

---

## 🎯 RESUMEN: Los 3 errores más críticos que consumieron más tiempo

1. **Pydantic cacheado** (1 hora) → Solución: usar `Request.json()` directamente
2. **`attachListeners()` antes del DOM** (30 min) → Solución: `setTimeout(() => {...}, 0)`
3. **Caché del navegador** (20 min) → Solución: `Ctrl+Shift+R` siempre

---

**Total errores:** 10 categorizados  
**Total tiempo perdido:** ~2 horas  
**Lección principal:** **VERIFICAR CADA PASO. No asumir que algo funciona sin probarlo.**

---

## 📝 Comandos útiles para diagnóstico rápido

```powershell
# Backend: Verificar sintaxis
.\.venv\Scripts\python -m py_compile backend/models/schemas.py

# Backend: Test endpoint directo
Invoke-RestMethod -Uri "http://localhost:8000/api/session/create" -Method POST -Body '{"modo":null,"idioma":"es-419","duracion_s":72}' -ContentType "application/json"

# Backend: Ver OpenAPI schema
Invoke-RestMethod -Uri "http://localhost:8000/openapi.json" | ConvertTo-Json -Depth 10 > openapi.json

# Backend: Matar procesos y limpiar cache
Get-Process | Where-Object { $_.ProcessName -eq "python" } | Stop-Process -Force
Get-ChildItem -Path backend -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force

# Frontend: Verificar encoding
Get-Content frontend/js/slider.js -Encoding UTF8 | Select-Object -First 5
```

**Este documento debe consultarse ANTES de cualquier debugging futuro.**
