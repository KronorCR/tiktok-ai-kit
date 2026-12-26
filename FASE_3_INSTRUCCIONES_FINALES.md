# ✅ FASE 3 - Instrucciones Finales de Testing

**Estado:** Todo integrado y configurado. Servidor corriendo en background.

---

## 🎯 Resumen de lo Completado

✅ **Backend integrado:** 3 endpoints con funciones reales de `src/historia.py`  
✅ **Claves API configuradas:** `.env` actualizado con GROQ, GEMINI, etc.  
✅ **Servidor FastAPI:** Corriendo en `http://localhost:8000` (TerminalId: 5)  
✅ **Documentación:** 5 guías creadas + script debug

---

## 🧪 Cómo Probar AHORA (Método Más Fácil)

### Opción 1: Swagger UI ⭐ RECOMENDADA

**Ventaja:** Interfaz visual, no requiere comandos

```
1. Abre Chrome/Edge: http://localhost:8000/api/docs

2. Busca "POST /api/historia/generar-ideas"

3. Click en el endpoint para expandirlo

4. Click botón "Try it out" (arriba a la derecha)

5. (Opcional) Cambiar el JSON:
   {
     "estilo_nombre": "terror"
   }

6. Click botón "Execute" (azul grande)

7. ESPERAR 5-15 segundos (verás spinner)

8. Ver respuesta abajo en "Response body"
```

**Resultado esperado:**
```json
{
  "ideas": [
    "Un científico descubre que su laboratorio es una simulación",
    "Dos androides compiten por el último chip cuántico",
    "Una IA debe elegir entre salvar a su creador o liberar a la humanidad"
  ]
}
```

---

### Opción 2: PowerShell Manual

**Si PowerShell pide confirmación de scripts, prueba directamente en la terminal:**

```powershell
# Paso 1: Abrir PowerShell NUEVA ventana
# (el servidor debe seguir corriendo en otra ventana)

# Paso 2: Cambiar a directorio
cd c:\ProyectoTikTok

# Paso 3: Ejecutar comando
$body = '{"estilo_nombre":"terror"}' 
Invoke-RestMethod -Uri "http://localhost:8000/api/historia/generar-ideas" -Method POST -Body $body -ContentType "application/json"
```

**Tiempo:** 5-15 segundos  
**Resultado:** Verás las 3 ideas directamente en la consola

---

### Opción 3: Navegador + JSON Formatter

Si tienes extensión de JSON en Chrome:

```
1. Instalar extensión: JSON Formatter (opcional)

2. Abrir DevTools (F12)

3. Ir a Console

4. Pegar y ejecutar:

fetch('http://localhost:8000/api/historia/generar-ideas', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ estilo_nombre: 'terror' })
})
.then(r => r.json())
.then(data => console.log(data.ideas))
```

---

## 📊 Qué Verificar

### ✅ Criterio de Éxito

- [ ] Endpoint responde HTTP 200 (no 500)
- [ ] Retorna 3 ideas diferentes
- [ ] Ideas tienen personaje + conflicto coherente
- [ ] NO aparece "zanahoria espía" (eso era el mock)
- [ ] Latencia < 20 segundos

### ❌ Posibles Errores

| Error | Causa | Solución |
|-------|-------|----------|
| HTTP 500 "todos los providers fallaron" | Clave API inválida | Verificar `.env` |
| "Connection refused" | Servidor no corriendo | Ver sección "Servidor Detenido" abajo |
| Timeout > 30s | Groq rate limit | Esperar 1 minuto, reintentar |
| JSON parsing error | LLM retornó texto inválido | Reintentar 1-2 veces |

---

## 🔧 Si el Servidor se Detenó

Si el servidor FastAPI no está corriendo:

```powershell
cd c:\ProyectoTikTok
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```

**Dejar esa ventana abierta** (el servidor queda corriendo allí).

Luego probar en **otra ventana PowerShell**.

---

## 📸 Evidencia (Opcional)

Si quieres documentar el testing, toma captura de:

1. Swagger UI mostrando "Response body" con las 3 ideas
2. PowerShell con output del `Invoke-RestMethod`
3. Console del navegador con el `console.log(data.ideas)`

Guardar como `test_fase3_ok.png` en carpeta del proyecto.

---

## 🎯 Siguiente Paso Después del Testing

### Si Funciona (1 endpoint OK)

Responder: **"FASE 3 OK"**

Continuamos a **FASE 4:**
- Frontend Paso 1: Elegir Estilo (tarjetas, ver estilo propio)
- Frontend Paso 2: Elegir Versión (3 opciones generadas)
- Frontend Paso 3: Desglose Escenas (tabla editable)

**Duración FASE 4:** 5-6 días

### Si Hay Error

Responder con mensaje de error completo:
- Código HTTP (500, 404, etc.)
- Mensaje de error del servidor
- Captura de pantalla (opcional)

---

## 📂 Archivos Disponibles

```
FASE_3_GUIA_TESTING.md                   ← Guía detallada 10 páginas
COMO_PROBAR_FASE3_LOCAL.md                ← Guía rápida 3 opciones
FASE_3_RESUMEN_TESTING_COMPLETO.md        ← Resumen + troubleshooting
FASE_3_INSTRUCCIONES_FINALES.md           ← Este archivo
test_endpoint_local.py                    ← Script Python debug
test_api_simple.ps1                       ← Script PowerShell test
```

---

## 🚀 Commits FASE 3

```bash
git log --oneline feature/fastapi-v2 | head -n 5

d245c5a docs: guias testing FASE 3 y script debug local
0330315 docs: guia completa testing FASE 3 endpoints LLM
df06acf docs: resumen ejecutivo FASE 3 integracion completa
a6fd24b docs: actualizar plan FASE 3 completa
0e2c8cf feat(fase3): Integracion completa LLM historia con funciones reales
```

---

## 💰 Consumo Estimado

| Acción | Tokens | Costo USD |
|--------|--------|-----------|
| 1 test `/generar-ideas` | 300-500 | $0.001 |
| 3 tests (todos endpoints) | 3000-5000 | $0.015 |

**Total FASE 3 completa:** < $0.02 USD

---

**Estado Final:** ✅ Todo listo. Usa **Swagger UI** (opción más fácil) para probar.

**Tu acción:** Probar 1 endpoint y reportar "FASE 3 OK" o error encontrado.
