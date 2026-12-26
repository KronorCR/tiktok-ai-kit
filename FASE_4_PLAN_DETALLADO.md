# 🎨 FASE 4 - Frontend Pasos 1-3 (Estilo, Versiones, Desglose)

**Fecha inicio:** 25 diciembre 2024, 23:05  
**Duración estimada:** 5-6 días  
**Estado:** ⏳ Iniciando

---

## 🎯 Objetivos FASE 4

Crear el frontend para los primeros 3 pasos del flujo de usuario:

1. **Paso 1: Elegir Estilo** - Tarjetas de estilos visuales + modal estilo propio
2. **Paso 2: Elegir Versión** - Generar ideas, expandir, elegir entre 3 versiones
3. **Paso 3: Desglose Escenas** - Tabla editable de escenas con diálogos

---

## 📋 Sub-Fases

### **FASE 4.1: Paso 1 - Elegir Estilo** (1-2 días)

#### Objetivos
- [ ] Leer estilos desde JSON local o endpoint
- [ ] Renderizar tarjetas de estilos (grid responsive)
- [ ] Modal "Ver estilo propio" con formulario
- [ ] Guardar estilo elegido en sessionStorage
- [ ] Botón "Siguiente" habilitado solo si hay estilo

#### Componentes a Crear
```
frontend/js/pasos/paso1-estilo.js
frontend/js/components/tarjeta-estilo.js
frontend/js/components/modal-estilo-propio.js
frontend/css/paso1-estilo.css
frontend/assets/estilos.json (si no hay endpoint)
```

#### Estructura Estilo
```json
{
  "id": "estilo_1",
  "nombre": "Animales Marinos",
  "descripcion": "Criaturas del océano en aventuras submarinas",
  "imagen_preview": "/assets/estilos/marino.jpg",
  "style_prompt": "Underwater scene, marine animals, coral reefs...",
  "ejemplos": ["Pulpo detective", "Ballena sabia"]
}
```

#### UI/UX
- Grid 3 columnas en desktop, 1 en mobile
- Hover effect en tarjetas
- Estilo seleccionado con borde azul
- Modal overlay con fondo semi-transparente

---

### **FASE 4.2: Paso 2 - Elegir Versión** (2-3 días)

#### Objetivos
- [ ] Integrar endpoint `/api/historia/generar-ideas`
- [ ] Mostrar 3 tarjetas de ideas con loading state
- [ ] Expandir idea elegida con `/api/historia/expandir-idea`
- [ ] Generar 3 versiones con `/api/historia/generar-versiones`
- [ ] Loading states (5-30s con spinner + mensaje)
- [ ] Guardar versión elegida en sessionStorage

#### Componentes a Crear
```
frontend/js/pasos/paso2-versiones.js
frontend/js/components/tarjeta-idea.js
frontend/js/components/tarjeta-version.js
frontend/js/components/loading-spinner.js
frontend/js/utils/loading-states.js
frontend/css/paso2-versiones.css
frontend/css/loading.css
```

#### Flujo Paso 2
```
1. Usuario entra → Llamar /generar-ideas (5-10s)
   └─ Mostrar spinner: "Generando 3 ideas con IA..."

2. Mostrar 3 tarjetas de ideas
   └─ Usuario elige 1 idea

3. Llamar /expandir-idea (10-15s)
   └─ Mostrar spinner: "Expandiendo tu idea..."

4. Llamar /generar-versiones (20-30s)
   └─ Mostrar spinner: "Generando 3 versiones..."
   └─ Progress bar (fake progress basado en tiempo)

5. Mostrar 3 tarjetas de versiones
   └─ Usuario elige 1 versión
   └─ Botón "Siguiente"
```

#### Loading States
```javascript
// Ejemplo estructura
{
  estado: 'cargando' | 'exito' | 'error',
  mensaje: 'Generando 3 ideas con IA...',
  progreso: 0-100, // opcional, fake progress
  tiempo_estimado: '5-10 segundos'
}
```

---

### **FASE 4.3: Paso 3 - Desglose Escenas** (2 días)

#### Objetivos
- [ ] Mostrar tabla de escenas desde versión elegida
- [ ] Columnas: Orden, Acción, Duración, Diálogos
- [ ] Edición inline de diálogos (contenteditable)
- [ ] Botón "Guardar cambios" (actualiza sessionStorage)
- [ ] Validación: cada escena debe tener acción

#### Componentes a Crear
```
frontend/js/pasos/paso3-desglose.js
frontend/js/components/tabla-escenas.js
frontend/js/components/editor-dialogo-inline.js
frontend/css/paso3-desglose.css
frontend/css/tabla.css
```

#### Estructura Escena
```json
{
  "orden": 1,
  "inicio": 0.0,
  "fin": 6.0,
  "duracion_s": 6,
  "accion": "El detective pulpo investiga una cueva misteriosa",
  "dialogos": [
    {
      "personaje": "Pulpo",
      "texto": "Algo no está bien aquí...",
      "tiempo": 2.5
    }
  ]
}
```

#### UI/UX
- Tabla responsive con scroll horizontal en mobile
- Row hover effect
- Edición inline con placeholder "Click para editar"
- Botón "Agregar diálogo" por escena
- Validación visual (borde rojo si falta acción)

---

## 🗂️ Estructura de Archivos Final

```
frontend/
├── index.html                        (ya existe, actualizar)
├── css/
│   ├── styles.css                    (base, ya existe)
│   ├── paso1-estilo.css              ← NUEVO
│   ├── paso2-versiones.css           ← NUEVO
│   ├── paso3-desglose.css            ← NUEVO
│   ├── loading.css                   ← NUEVO
│   ├── tabla.css                     ← NUEVO
│   └── components.css                ← NUEVO
├── js/
│   ├── app.js                        (ya existe, actualizar)
│   ├── api.js                        (ya existe, agregar métodos)
│   ├── state.js                      (ya existe)
│   ├── pasos/
│   │   ├── paso0-inicio.js           (ya existe)
│   │   ├── paso1-estilo.js           ← NUEVO
│   │   ├── paso2-versiones.js        ← NUEVO
│   │   └── paso3-desglose.js         ← NUEVO
│   ├── components/
│   │   ├── slider-duracion.js        (ya existe)
│   │   ├── tarjeta-estilo.js         ← NUEVO
│   │   ├── tarjeta-idea.js           ← NUEVO
│   │   ├── tarjeta-version.js        ← NUEVO
│   │   ├── modal-estilo-propio.js    ← NUEVO
│   │   ├── loading-spinner.js        ← NUEVO
│   │   ├── tabla-escenas.js          ← NUEVO
│   │   └── editor-dialogo-inline.js  ← NUEVO
│   └── utils/
│       └── loading-states.js         ← NUEVO
└── assets/
    ├── estilos.json                  ← NUEVO (si no hay endpoint)
    └── estilos/                      ← NUEVO (imágenes preview)
        ├── marino.jpg
        ├── medieval.jpg
        └── ...
```

---

## 🔄 Flujo Completo Usuario (Pasos 0-3)

```
PASO 0 (ya funciona):
  Usuario elige: Modo, Idioma, Duración
  → sessionStorage: { modo, idioma, duracion_s, num_partes }

PASO 1 (nuevo):
  Usuario elige: Estilo visual
  → sessionStorage.estilo = { id, nombre, style_prompt, ... }

PASO 2 (nuevo):
  1. Backend genera 3 ideas (5-10s)
  2. Usuario elige 1 idea
  3. Backend expande idea → ficha (10-15s)
  4. Backend genera 3 versiones (20-30s)
  5. Usuario elige 1 versión
  → sessionStorage.idea = "..."
  → sessionStorage.ficha = { personajes, planos, ... }
  → sessionStorage.version = { angulo, titulo, gancho, ... }

PASO 3 (nuevo):
  Usuario ve tabla de escenas (desde version.planos)
  Usuario edita diálogos inline
  Usuario guarda cambios
  → sessionStorage.escenas = [ {...}, {...}, ... ]

PASO 4 (futuro):
  Usuario ajusta timing, agrega efectos...
```

---

## 🎨 Diseño Visual

### Paleta de Colores (mantener de Streamlit)
```css
:root {
  --primary: #0068C9;
  --primary-dark: #0056a3;
  --secondary: #83C9FF;
  --success: #09AB3B;
  --warning: #FFA421;
  --error: #FF2B2B;
  --bg: #FFFFFF;
  --bg-secondary: #F0F2F6;
  --text: #262730;
  --text-secondary: #808495;
  --border: #E6EBF1;
}
```

### Componentes Reutilizables

#### Tarjeta Base
```css
.tarjeta {
  background: var(--bg);
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.tarjeta:hover {
  border-color: var(--secondary);
  box-shadow: 0 4px 12px rgba(0, 104, 201, 0.15);
  transform: translateY(-2px);
}

.tarjeta.seleccionada {
  border-color: var(--primary);
  box-shadow: 0 4px 12px rgba(0, 104, 201, 0.25);
}
```

#### Loading Spinner
```css
.spinner {
  width: 48px;
  height: 48px;
  border: 4px solid var(--bg-secondary);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
```

---

## 🧪 Testing por Sub-Fase

### FASE 4.1 Testing
- [ ] Tarjetas de estilos se cargan correctamente
- [ ] Hover effect funciona
- [ ] Selección de estilo persiste visualmente
- [ ] Modal se abre/cierra correctamente
- [ ] Estilo propio se guarda en sessionStorage
- [ ] Botón "Siguiente" se habilita al seleccionar

### FASE 4.2 Testing
- [ ] Endpoint `/generar-ideas` se llama correctamente
- [ ] Loading spinner aparece durante 5-10s
- [ ] 3 ideas se muestran como tarjetas
- [ ] Selección de idea funciona
- [ ] Loading para expandir idea (10-15s)
- [ ] Loading para generar versiones (20-30s)
- [ ] 3 versiones se muestran correctamente
- [ ] Versión elegida se guarda en sessionStorage

### FASE 4.3 Testing
- [ ] Tabla de escenas se renderiza desde sessionStorage
- [ ] Edición inline de diálogos funciona
- [ ] Guardar cambios actualiza sessionStorage
- [ ] Validación de campos requeridos
- [ ] Tabla responsive en mobile

---

## 📊 Endpoints a Usar

| Endpoint | Usado en | Latencia | Provider |
|----------|----------|----------|----------|
| `/api/historia/generar-ideas` | Paso 2.1 | 5-10s | Groq |
| `/api/historia/expandir-idea` | Paso 2.3 | 10-15s | Gemini |
| `/api/historia/generar-versiones` | Paso 2.4 | 20-30s | Groq + Gemini |
| `/api/session/update` | Paso 1,2,3 | <1s | Local |

---

## 🚀 Plan de Ejecución

### Día 1: FASE 4.1 - Paso 1 Estilo
- [ ] Crear `paso1-estilo.js` base
- [ ] Crear componente `tarjeta-estilo.js`
- [ ] Crear `estilos.json` con 5-10 estilos
- [ ] Crear CSS para grid responsive
- [ ] Testing básico

### Día 2: FASE 4.1 - Modal Estilo Propio
- [ ] Crear `modal-estilo-propio.js`
- [ ] Formulario: nombre, descripción, style_prompt
- [ ] Integrar con sessionStorage
- [ ] Testing completo Paso 1

### Día 3: FASE 4.2 - Paso 2 Ideas
- [ ] Crear `paso2-versiones.js` base
- [ ] Integrar `/generar-ideas`
- [ ] Crear `loading-spinner.js`
- [ ] Crear `tarjeta-idea.js`
- [ ] Testing con API real

### Día 4: FASE 4.2 - Paso 2 Versiones
- [ ] Integrar `/expandir-idea`
- [ ] Integrar `/generar-versiones`
- [ ] Crear `tarjeta-version.js`
- [ ] Loading states avanzados
- [ ] Testing completo Paso 2

### Día 5: FASE 4.3 - Paso 3 Desglose
- [ ] Crear `paso3-desglose.js`
- [ ] Crear `tabla-escenas.js`
- [ ] Edición inline de diálogos
- [ ] Validaciones
- [ ] Testing completo Paso 3

### Día 6: Integración y Testing Final
- [ ] Flujo completo Paso 0 → Paso 3
- [ ] Pulir estilos CSS
- [ ] Testing responsive mobile
- [ ] Documentar FASE 4 completa

---

## 📝 Notas Técnicas

### SessionStorage Schema
```javascript
{
  session_id: "abc123",
  
  // Paso 0
  modo: "nueva_historia",
  idioma: "es-419",
  duracion_s: 72,
  num_partes: 1,
  
  // Paso 1
  estilo: {
    id: "estilo_marino",
    nombre: "Animales Marinos",
    style_prompt: "...",
    es_personalizado: false
  },
  
  // Paso 2
  idea_elegida: "Un pulpo detective investiga...",
  ficha: {
    personajes: [...],
    planos: [...],
    hook_texto: "...",
    tesis_central: "..."
  },
  version_elegida: {
    id: 2,
    angulo: "Giro del mecanismo",
    titulo: "...",
    gancho: "...",
    giro_clave: "..."
  },
  
  // Paso 3
  escenas_editadas: [
    { orden: 1, accion: "...", dialogos: [...] },
    ...
  ]
}
```

### Error Handling
```javascript
// Patrón para llamadas LLM
try {
  mostrarLoading('Generando ideas...');
  const response = await api.generarIdeas(estilo);
  ocultarLoading();
  mostrarIdeas(response.ideas);
} catch (error) {
  ocultarLoading();
  mostrarError('No se pudieron generar ideas. Intenta de nuevo.');
  console.error(error);
}
```

---

## 🎯 Criterios de Éxito FASE 4

- [ ] **Paso 1 funciona:** Usuario puede elegir estilo o crear propio
- [ ] **Paso 2 funciona:** Usuario puede generar y elegir versión (con loading states)
- [ ] **Paso 3 funciona:** Usuario puede ver/editar escenas
- [ ] **Flujo completo:** Paso 0 → Paso 1 → Paso 2 → Paso 3 sin errores
- [ ] **Responsive:** UI funciona en desktop y mobile
- [ ] **SessionStorage:** Todos los datos persisten correctamente
- [ ] **Testing real:** Al menos 1 flujo completo con LLM real

---

**Estado:** 📋 Plan detallado creado  
**Siguiente:** Iniciar FASE 4.1 (Paso 1 - Elegir Estilo)

**¿Continuar?** Responde "continuar" o "4.1" para iniciar desarrollo.
