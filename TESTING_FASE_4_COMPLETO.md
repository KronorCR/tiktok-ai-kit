# 🧪 Testing FASE 4 - Flujo Completo

**Fecha:** 26 diciembre 2024  
**Commits:** `7bdd61d`, `cdb39a2`  
**Estado:** ✅ Listo para testing

---

## 🚀 Iniciar servidor

```bash
# Desde c:\ProyectoTikTok
.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000
```

**Abrir navegador:** `http://localhost:8000`

---

## ✅ PASO 0: Configuración Inicial

### **Testing básico:**

1. **Verificar hero:**
   - ✅ Título: "🎬 TikTok Historia Generator"
   - ✅ Subtítulo: "Crea historias virales con IA"

2. **Verificar 3 tarjetas de modo:**
   - ✅ Nueva historia (✨)
   - ✅ Remake (🔄)
   - ✅ Segunda parte (➕)

3. **Verificar selector de idioma:**
   - ✅ 4 opciones: Español 🇲🇽, Inglés 🇺🇸, Francés 🇫🇷, Alemán 🇩🇪
   - ✅ Frases de ejemplo por idioma

4. **Verificar slider de duración:**
   - ✅ Rango: 40-120 segundos
   - ✅ Tira de película se llena progresivamente
   - ✅ Tiempo muestra formato M:SS

### **Testing flujo "Nueva historia":**

1. Escribir idea en textarea:
   ```
   Una zanahoria descubre que su vecino es espía
   ```

2. Click "Elegir Nueva historia"
   - ✅ Tarjeta se marca como "Modo seleccionado actualmente"
   - ✅ Fondo azul en la tarjeta

3. Verificar botón "Continuar":
   - ✅ Aparece mensaje: "✅ Todo listo para continuar"
   - ✅ Botón habilitado: "Continuar al Paso 1 (Elegir Estilo) ➡"

4. **NO hacer clic aún** en Continuar

### **Testing flujo "Remake":**

1. Click "Elegir archivo" en tarjeta Remake

2. Seleccionar video: `SaveTik.io_77...21531670.mp4`

3. Verificar:
   - ✅ Aparece: "Archivo: SaveTik.io_77...21531670.mp4"
   - ✅ Indicador cambia a: "✅ Video listo"
   - ✅ Botón "Elegir Remake" se habilita

4. Click "Elegir Remake"
   - ✅ Tarjeta se marca como activa
   - ✅ Mensaje: "✅ Todo listo para continuar"
   - ✅ Botón "Continuar" habilitado

### **Testing flujo "Segunda parte":**

1. Click "Elegir archivo" en tarjeta Segunda parte

2. Seleccionar video de primera parte

3. Verificar:
   - ✅ Aparece nombre del archivo
   - ✅ Indicador: "✅ Video listo"
   - ✅ Botón habilitado

4. Click "Elegir Segunda parte"
   - ✅ Se marca como activo
   - ✅ Botón "Continuar" habilitado

---

## ✅ PASO 1: Elegir Estilo

### **Desde Paso 0:**

1. Elegir modo "Nueva historia" con idea escrita
2. Click "Continuar al Paso 1 (Elegir Estilo) ➡"

### **Verificar Paso 1:**

1. **10 tarjetas de estilos:**
   - ✅ Animales Marinos 🐙
   - ✅ Época Medieval 🏰
   - ✅ Ciencia Ficción 🚀
   - ✅ Terror Psicológico 👻
   - ✅ Comedia Absurda 🤪
   - ✅ Western 🤠
   - ✅ Anime 🎌
   - ✅ Steampunk ⚙️
   - ✅ Noir 🕵️
   - ✅ Fantasía Épica 🧙

2. **Hover sobre tarjetas:**
   - ✅ Borde azul
   - ✅ Sombra sutil
   - ✅ Transform translateY(-4px)

3. **Seleccionar estilo:**
   - Click en "Animales Marinos"
   - ✅ Tarjeta se marca con borde azul grueso
   - ✅ Checkmark ✓ aparece

4. **Modal "Tu propio estilo":**
   - Click "Tu propio estilo"
   - ✅ Modal se abre
   - ✅ Formulario con 3 campos:
     - Nombre del estilo
     - Descripción
     - Style prompt
   - ✅ Botón "Crear estilo"
   - ✅ Botón "Cancelar"

5. **Crear estilo personalizado:**
   - Nombre: "Cyberpunk Japonés"
   - Descripción: "Neon, katanas, hackers"
   - Prompt: "Neon-lit Tokyo, cybernetic samurai..."
   - Click "Crear estilo"
   - ✅ Modal se cierra
   - ✅ Estilo aparece seleccionado

6. **Navegación:**
   - ✅ Botón "⬅ Anterior" (vuelve a Paso 0)
   - ✅ Botón "Siguiente ➡" (va a Paso 2)

---

## ✅ PASO 2: Elegir Versión (con LLM)

**IMPORTANTE:** Este paso hace llamadas LLM reales (5-30s)

### **Flujo completo:**

1. **Paso 2.1: Generar 3 ideas**
   - Se llama automáticamente al entrar
   - ✅ Loading spinner aparece
   - ✅ Mensaje: "Generando 3 ideas con IA..."
   - ✅ Progress bar fake (0% → 90%)
   - ✅ Tiempo estimado: "5-10 segundos"
   - **Esperar 5-10s**
   - ✅ 3 tarjetas de ideas aparecen

2. **Elegir idea:**
   - Click en una idea (ej: "Pulpo detective")
   - ✅ Tarjeta se marca
   - ✅ Botón "✓ Elegir esta idea" aparece

3. **Paso 2.2: Expandir idea**
   - Click "✓ Elegir esta idea"
   - ✅ Loading: "Expandiendo tu idea..."
   - ✅ Progress bar (0% → 90%)
   - ✅ Tiempo: "10-15 segundos"
   - **Esperar 10-15s**

4. **Paso 2.3: Generar 3 versiones**
   - Se llama automáticamente
   - ✅ Loading: "Generando 3 versiones..."
   - ✅ Tiempo: "20-30 segundos"
   - **Esperar 20-30s**
   - ✅ 3 tarjetas de versiones aparecen con:
     - Ángulo narrativo
     - Título
     - Gancho (3 beats)
     - Giro clave

5. **Elegir versión:**
   - Click en una versión
   - ✅ Se marca
   - ✅ Botón "✓ Elegir esta versión"

6. **Regenerar versiones:**
   - Click "🔄 Generar otras 3 versiones"
   - ✅ Vuelve a generar (20-30s)
   - ✅ Nuevas 3 versiones

7. **Navegación:**
   - ✅ "⬅ Anterior" (Paso 1)
   - ✅ "Siguiente ➡" (Paso 3) - habilitado solo si hay versión elegida

---

## ✅ PASO 3: Desglose Escenas

### **Verificar:**

1. **Tabla de escenas:**
   - ✅ Columnas: Orden, Descripción Visual, Diálogos, Acciones
   - ✅ Filas con escenas generadas automáticamente

2. **Edición inline:**
   - Click en campo "Descripción visual"
   - ✅ Se vuelve editable (contenteditable)
   - ✅ Escribir texto
   - ✅ Al salir (blur), se guarda

3. **Diálogos:**
   - ✅ Lista de diálogos por escena
   - Click en texto de diálogo
   - ✅ Editable inline
   - ✅ Botón "❌" para eliminar
   - Click "+ Agregar diálogo"
   - ✅ Nuevo diálogo aparece

4. **Escenas:**
   - Click "➕ Agregar escena"
   - ✅ Nueva fila aparece
   - Click "🗑️" en una escena
   - ✅ Escena se elimina

5. **Contador:**
   - ✅ Total escenas actualiza dinámicamente
   - ✅ Total diálogos actualiza dinámicamente

6. **Navegación:**
   - ✅ "⬅ Anterior" (Paso 2)
   - ✅ "Siguiente ➡" (Paso 4)

---

## ✅ PASO 4: Personajes (con LLM)

**IMPORTANTE:** Este paso hace llamada LLM (20-30s)

### **Flujo:**

1. **Generación automática:**
   - Al entrar, se llama `/api/historia/generar-personajes`
   - ✅ Loading: "Generando fichas completas de personajes..."
   - ✅ Tiempo: "20-30 segundos"
   - **Esperar 20-30s**

2. **Stats de personajes:**
   - ✅ Total personajes
   - ✅ Protagonistas
   - ✅ Antagonistas
   - ✅ Secundarios

3. **Fichas de personajes:**
   - ✅ Por cada personaje:
     - Nombre editable (click para editar)
     - Rol (dropdown: Protagonista/Antagonista/Secundario)
     - Resumen narrativo (editable)
     - **Apariencia física** (expandible):
       - Edad aparente, complexión, rostro, ojos, cabello, tono piel, rasgos distintivos
     - **Vestuario** (expandible):
       - Prendas, accesorios, paleta colores, texturas
     - **Expresiones** (expandible):
       - Expresión base, gestos, postura
     - **Ancla de consistencia:**
       - Campo editable (35-60 palabras)
       - Contador de palabras en tiempo real
       - Color verde si 35-60, amarillo si fuera de rango
     - **Reglas de continuidad:**
       - Lista editable
       - Botón "❌" para eliminar
       - Botón "+ Agregar regla"
     - **Prompt visual final:**
       - Se calcula automáticamente
       - Botón "📋 Copiar prompt"

4. **Colapsar/Expandir:**
   - Click en header de ficha
   - ✅ Ficha se colapsa/expande

5. **Copiar prompt:**
   - Click "📋 Copiar prompt"
   - ✅ Prompt copiado al portapapeles
   - ✅ Botón cambia a "✓ Copiado" por 2s

6. **Nota de coherencia grupal:**
   - Campo editable al final
   - ✅ Describe relación visual entre personajes

7. **Navegación:**
   - ✅ "⬅ Anterior" (Paso 3)
   - ✅ "Siguiente ➡" (Paso 5) - futuro

---

## 🐛 Bugs conocidos a verificar:

### **Bug 1: Video Remake/Segunda parte** ✅ ARREGLADO
- [x] Video se sube correctamente
- [x] Indicador cambia a "✅ Video listo"
- [x] Botón se habilita
- [x] Puede continuar sin error

### **Bug 2: Botón Continuar Paso 0** ✅ ARREGLADO
- [x] Botón aparece al final
- [x] Validación correcta
- [x] Navega a Paso 1

---

## 📊 Checklist de testing completo:

```
[ ] Paso 0: Configuración
    [ ] Tarjetas de modo
    [ ] Selector idioma
    [ ] Slider duración
    [ ] Botón Continuar
    [ ] Nueva historia con idea
    [ ] Remake con video
    [ ] Segunda parte con video

[ ] Paso 1: Estilo
    [ ] 10 estilos predefinidos
    [ ] Hover effects
    [ ] Selección
    [ ] Modal estilo propio
    [ ] Crear estilo personalizado
    [ ] Navegación

[ ] Paso 2: Versiones (LLM)
    [ ] Generar 3 ideas (5-10s)
    [ ] Elegir idea
    [ ] Expandir idea (10-15s)
    [ ] Generar 3 versiones (20-30s)
    [ ] Elegir versión
    [ ] Regenerar versiones
    [ ] Loading states correctos
    [ ] Navegación

[ ] Paso 3: Desglose
    [ ] Tabla escenas
    [ ] Edición inline descripción
    [ ] Edición inline diálogos
    [ ] Agregar/eliminar diálogos
    [ ] Agregar/eliminar escenas
    [ ] Contador dinámico
    [ ] Navegación

[ ] Paso 4: Personajes (LLM)
    [ ] Generación automática (20-30s)
    [ ] Stats personajes
    [ ] Fichas completas
    [ ] Edición campos
    [ ] Ancla consistencia (contador palabras)
    [ ] Reglas continuidad
    [ ] Prompt visual final
    [ ] Copiar prompt
    [ ] Colapsar/expandir
    [ ] Nota coherencia grupal
    [ ] Navegación

[ ] Integración completa
    [ ] Flujo Paso 0 → 1 → 2 → 3 → 4 sin errores
    [ ] Datos persisten en sessionStorage
    [ ] Re-renderizados correctos
    [ ] No hay errores en consola
```

---

## 🎯 Criterios de éxito:

✅ **Usuario puede completar flujo completo Paso 0-4 sin errores**  
✅ **Todas las llamadas LLM funcionan (Paso 2 y 4)**  
✅ **Edición inline funciona (Paso 3 y 4)**  
✅ **Navegación entre pasos es fluida**  
✅ **Datos persisten correctamente**  
✅ **UI responsive en desktop**

---

**Estado:** 🚀 **LISTO PARA TESTING**

Inicia FastAPI y sigue este documento paso a paso para validar FASE 4 completa.
