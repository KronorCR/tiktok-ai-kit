# REPORTE DE DIAGNÓSTICO - Paso 1 Estilo

## Error reportado por el usuario

```
app.js:10 TikTok Historia Generator V2 - Loaded
app.js:198 Sesión existente cargada: 412bf87bbf49
app.js:147 Uncaught (in promise) TypeError: Paso1Estilo is not a constructor
    at cargarPaso (app.js:147:23)
paso1-estilo.js:30 Error cargando estilos: SyntaxError: Unexpected token '<', "<!DOCTYPE "... is not valid JSON
```

## Análisis sistemático

### PROBLEMA 1: Lógica de sesiones INCORRECTA

**Causa raíz**: `frontend/js/app.js` implementa lógica que NO existe en `app_v2.py`

**En app_v2.py** (líneas 394-399):
```python
if "proyecto" not in st.session_state:
    proyecto = crear_proyecto_nuevo()  # SIEMPRE nuevo
    st.session_state["proyecto"] = proyecto
```

**En frontend/js/app.js** (líneas 190-210) - INCORRECTO:
```javascript
let sessionId = getSessionId();
if (sessionId) {
    const response = await getSession(sessionId);  // ✗ NO DEBE HACER ESTO
    proyecto = response.proyecto;
}
```

**Comportamiento correcto**:
1. Al inicio → Crear sesión NUEVA siempre
2. Sidebar → Mostrar selectbox para "Cargar sesión existente"
3. Usuario elige → Llama endpoint para cargar

### PROBLEMA 2: Catch-all capturando rutas API

**Causa raíz**: `backend/main.py` línea 44

```python
if full_path.startswith("api/"):  # ✗ full_path NO incluye "/"
```

`full_path` en FastAPI = `"api/catalogo-estilos"` (sin `/` inicial)

**Fix aplicado**:
```python
if full_path.startswith("api") or full_path == "health":  # ✓ Correcto
```

### PROBLEMA 3: Error "Paso1Estilo is not a constructor"

**Estado**: AÚN NO VERIFICADO

**Hipótesis**: 
- El módulo `paso1-estilo.js` está sintácticamente correcto (75 llaves balanceadas)
- Todos los métodos existen y están definidos
- Exportación `export class Paso1Estilo` es correcta
- No hay peticiones HTTP a `/js/pasos/paso1-estilo.js` en los logs

**Posible causa**: El import dinámico falla ANTES de hacer la petición HTTP, posiblemente por:
1. Error en las dependencias (`api.js` o `state.js`)
2. El módulo se carga pero la clase no se exporta correctamente
3. Hay un error de sintaxis que impide la carga del módulo

## Acciones pendientes

1. ✗ **NO ARREGLADO**: Revertir lógica de sesiones en `app.js` para que coincida con `app_v2.py`
2. ✓ **ARREGLADO**: Catch-all de FastAPI
3. ✗ **NO VERIFICADO**: Error "Paso1Estilo is not a constructor"
   - Necesita refresh del navegador para ver script de debug
   - Script agregado en `index.html` para capturar error exacto

## Próximos pasos

1. Usuario debe refrescar navegador en `http://localhost:8000`
2. Revisar console logs con prefijo `[DEBUG]`
3. Reportar output exacto
4. **NO arreglar nada hasta confirmar causa raíz con usuario**
