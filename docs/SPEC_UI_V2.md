# SPEC UI V2 — Flujo completo de producción

> Versión 1.0 · 2026-12-06
> Este documento es el contrato entre el backend (Kiro) y la UI (Antigravity).
> Leerlo completo antes de codear cualquier paso.

---

## Visión general

La app guía al usuario por 8 pasos para producir un video TikTok completo:
Inicio → Estilo → Historia → Desglose → Personajes → Escenarios → Animación → Título/Portada → Publicación

Cada paso guarda su estado en la BD (tabla `proyectos`) y en un archivo de sesión JSON
(`data/sessions/<session_id>.json`) para poder reanudar en cualquier momento.

---

## Estado global del proyecto

```json
{
  "session_id": "uuid",
  "modo": "nueva_historia | remake | segunda_parte",
  "video_referencia": "ruta/al/video.mp4",
  "estilo_id": "fruta_disney",
  "run_id": "uuid del pipeline Ollama",
  "motor": "ollama | gemini",
  "paso_actual": "historia",
  "pasos_completos": ["inicio", "estilo"],
  "created_at": "2026-12-06T12:00:00"
}
```

---

## Paso 0 — Inicio

### Qué ve el usuario
Tres tarjetas grandes para elegir el modo:

| Modo | Descripción | Requiere |
|:--|:--|:--|
| **Nueva historia** | Crea un guion original desde cero | Solo texto o idea |
| **Remake** | Recrea un video existente en otro estilo | Video de referencia |
| **Segunda parte** | Continúa la historia de un video anterior | Video de referencia |

### Qué guarda
```json
{ "modo": "remake", "video_referencia": "ruta/opcional" }
```

### Pasa al siguiente paso
Siempre → Estilo

---

## Paso 1 — Estilo

### Qué ve el usuario
Catálogo de estilos visuales en rejilla (ver `estilos_catalogo.json`).
- Tarjetas con imagen de referencia, nombre, descripción breve y etiquetas "Ideal para:"
- Modal al hacer clic: imagen grande, descripción técnica, botones Anterior/Siguiente, botón "Elegir este estilo"
- Opción al final: "Tu propio estilo" → sube imagen de referencia → Gemini extrae el estilo automáticamente

### Qué guarda
```json
{ "estilo_id": "fruta_disney", "estilo_custom_imagen": null }
```

### Pasa al siguiente paso
Siempre → Historia

---

## Paso 2 — Historia

### Qué ve el usuario

Después de elegir el estilo, el sistema genera **3 versiones de historia** adaptadas al video de referencia y al estilo elegido.

#### Layout: Grid 2×2

```
[ Versión 1: Adaptación fiel ]  [ Versión 2: Giro del mecanismo ]
[ Versión 3: Cambio de regla  ]  [ Versión 4: Crear mi historia  ]
```

Cada tarjeta (versiones 1-3) muestra:
- Número y nombre de la propuesta
- **Chips de personajes:** nombre · rol · rasgo visual (ej. "Zanahorio · protagonista · zanahoria naranja con hojas")
- **Sinopsis:** párrafo que reinterpreta la trama del video con el estilo elegido, cierra con gancho o pregunta de tensión
- Botón **"Elegir esta versión"**

La tarjeta 4 ("Crear mi historia") abre un modo editable donde el usuario parte de la historia base y cambia lo que quiera manualmente.

Botón inferior: **"Generar otras 3 versiones"** → regenera sin repetir las anteriores.

---

#### Dos modos de generación (tabs)

**Tab A — Ollama (gratis, local)**
- Usa el pipeline existente (`main.py run`) para extraer el contexto del video
- Llama a `qwen3:4b` para generar las 3 versiones en JSON estructurado
- Sin costo, tarda 3-8 min

**Tab B — Gemini (más preciso, ve los frames)**
- **Paso B1:** muestra grilla de micro-fotogramas extraídos del video (cada 1-2 seg), etiquetados con número, timestamp y tipo de plano
- **Paso B2:** botón "Copiar prompt" → el usuario lo ejecuta en Gemini Pro/Thinking adjuntando el video → pega la ficha devuelta en un textarea editable (human-in-the-loop para corregir nombres, diálogos, errores) → botón "Continuar"
- El resultado alimenta exactamente el mismo JSON estructurado que el modo Ollama

---

#### Esquema JSON de cada versión (Structured Output)

```json
{
  "id": 1,
  "titulo": "Le Remake",
  "angulo": "Adaptación fiel al video original con el estilo elegido",
  "source": "ollama | gemini | manual",
  "personajes": [
    {
      "id": "P1",
      "nombre": "Zanahorio",
      "rol": "protagonista",
      "rasgo_visual": "zanahoria naranja con hojas verdes en la coronilla",
      "descripcion_completa": "Personaje 3D estilo Fruta Disney. Cabeza de zanahoria..."
    }
  ],
  "sinopsis": "Un joven zanahoria descubre que su novia virtual de GTA existe en la vida real...",
  "gancho_final": "¿Pero qué secreto esconde su manzana de Adán tan marcada?",
  "tesis_central": "El amor virtual puede ser más real de lo que parece",
  "hook_categoria": "conflicto"
}
```

---

#### Reglas de generación de las 3 versiones

Cada versión ataca un ángulo distinto para que no se sientan como copias:

| Versión | Ángulo |
|:--|:--|
| 1 | Adaptación fiel/dramática del video original |
| 2 | Cambia el objeto o mecanismo clave de la trama |
| 3 | Giro de regla o prueba central — "¿qué pasa si...?" |

Al regenerar, se pasan los títulos anteriores como `excluded_angles` para evitar repeticiones.

---

#### Prompt de extracción para Gemini (Tab B)

```
Analiza este video como director de fotografía + script supervisor + sound designer.
Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta (sin explicaciones):

{
  "idioma": "código de idioma (ej: es-419)",
  "duracion_s": número entero,
  "total_planos": número entero,
  "tesis_central": "la idea central en una oración",
  "hook_texto": "primeras 1-2 oraciones exactas del audio",
  "hook_categoria": "uno de: pregunta_retorica, dato_sorprendente, conflicto, promesa, demostracion",
  "cta_texto": "llamado a la acción final o 'ninguno'",
  "personajes": [
    {
      "id": "P1",
      "nombre": "nombre o apodo del personaje",
      "rol": "protagonista | antagonista | secundario | narrador",
      "descripcion_visual": "descripción física detallada: tipo de personaje, cabeza, cuerpo, piel, cabello, rasgos, expresión habitual",
      "vestuario": "ropa, accesorios, colores"
    }
  ],
  "audio_timeline": [
    {
      "timestamp": "MM:SS",
      "hablante": "id del personaje o 'narrador' o 'sfx' o 'musica'",
      "emocion": "emoción o tono",
      "dialogo": "texto exacto dicho"
    }
  ],
  "planos": [
    {
      "id": número,
      "inicio": "MM:SS",
      "fin": "MM:SS",
      "accion": "qué ocurre en este plano",
      "encuadre": "tipo de plano (ej: plano entero, plano medio, primer plano)",
      "angulo": "ángulo de cámara (ej: frontal, picado, contrapicado)",
      "movimiento": "movimiento de cámara (ej: fija, zoom in, travelling)",
      "escenario": "lugar, ambiente, elementos de fondo",
      "iluminacion": "tipo de luz, color, momento del día"
    }
  ]
}
```

---

### Qué guarda

```json
{
  "motor": "ollama | gemini",
  "run_id": "uuid si usó Ollama",
  "ficha_maestra": { "...estructura arriba..." },
  "versiones_generadas": [ "...array de 3 versiones..." ],
  "excluded_angles": [ "Le Remake", "La Voisine" ],
  "version_elegida": { "...versión seleccionada o editada manualmente..." },
  "tesis_editada": "versión final aprobada por el usuario"
}
```

### Pasa al siguiente paso
Siempre → Desglose

---

## Paso 3 — Desglose

### Qué ve el usuario

Cuatro bloques funcionales a partir de la historia elegida:

**Bloque 1 — Tus personajes**
Tarjetas compactas: nombre · rasgo/fruta · rol · edad. Aviso: "¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al final."

**Bloque 2 — Tarjetas de escena (ESCENA 1...N)**
Cada tarjeta muestra:
- Número, título corto, duración estimada (ej. 10s)
- Personajes presentes en la escena
- Acción: descripción visual concreta (postura, gestos, qué mira cada personaje)
- Diálogos por personaje, editables directamente (click para modificar)

**Bloque 3 — Selector de HOOK (solo Escena 1)**
3 opciones de gancho categorizadas (reproche/aviso · pregunta/amenaza · revelación/cuestión) con vista previa de texto. Al elegir una, reemplaza el diálogo inicial de la Escena 1 (sigue siendo editable). Si el usuario cambia de hook después de editar, avisa visualmente que se actualizó la Escena 1.

**Bloque 4 — Cierre y orden del video**
- CTA sí/no al final
- Resumen de secuencia: Escena 1 → 2 → ... → N
- Duración total estimada (suma de `duration_sec`)
- Caja de correcciones: texto libre → revisión parcial (el modelo conserva intacto lo no mencionado)

---

### Esquema JSON del desglose

```json
{
  "characters": [
    {
      "id": "P1",
      "nombre": "Zanahorio",
      "rasgo": "cabeza de zanahoria naranja con hojas verdes",
      "rol": "protagonista",
      "edad_aparente": "25 años"
    }
  ],
  "hooks": [
    {
      "id": "H1",
      "categoria": "reproche/aviso",
      "texto_preview": "¡Mi esposo me engaña en mi propia casa!",
      "dialogues": [
        { "character_id": "P1", "text": "¡Mi esposo me engaña en mi propia casa!" }
      ]
    },
    {
      "id": "H2",
      "categoria": "pregunta/amenaza",
      "texto_preview": "¿Qué harías si descubres que te engañan hoy?",
      "dialogues": [
        { "character_id": "P1", "text": "¿Qué harías si descubres que te engañan hoy?" }
      ]
    },
    {
      "id": "H3",
      "categoria": "revelación/cuestión",
      "texto_preview": "Dicen que el amor ciega... pero el pegamento no.",
      "dialogues": [
        { "character_id": "P1", "text": "Dicen que el amor ciega... pero el pegamento no." }
      ]
    }
  ],
  "selected_hook_id": "H1",
  "scenes": [
    {
      "id": 1,
      "titulo": "La trampa",
      "duration_sec": 10,
      "characters_present": ["P1"],
      "action": "P1 aplica pegamento en sus tacones rojos con expresión decidida. Zoom in lento a sus manos.",
      "encuadre": "primer plano",
      "escenario": "vestidor iluminado, luces cálidas",
      "dialogues": [
        { "character_id": "P1", "text": "¡Mi esposo me engaña en mi propia casa!" }
      ]
    }
  ],
  "total_seconds": 93,
  "has_cta": true,
  "sequence_summary": "Escena 1 → Escena 2 → ... → Escena 9"
}
```

---

### Generación con Ollama

Prompt al LLM: recibe `ficha_maestra`, `version_elegida` y `estilo_data`. Devuelve el JSON de desglose en un solo llamado con schema estructurado.

**Reglas para el LLM:**
- `duration_sec` por escena debe ser proporcional al largo del diálogo + acción (4s mínimo, 15s máximo)
- `action` debe ser concreto y observable: postura, gestos, qué mira cada personaje
- 3 hooks distintos para la Escena 1 desde ángulos distintos
- En la caja de correcciones: revisión parcial, conservar intacto lo no mencionado

### Qué guarda
```json
{
  "breakdown": { "...objeto completo arriba..." },
  "breakdown_editado": true
}
```

### Pasa al siguiente paso
Siempre → Personajes

---

## Paso 4 — Personajes

### Qué ve el usuario

Biblia de personajes: una ficha por personaje con toda la información para mantener coherencia visual en Escenas y Animación.

**Por cada personaje:**

```
[Nombre] — [Rol: Protagonista / Antagonista / Secundario]

Resumen narrativo:        1-2 líneas sobre quién es y qué función cumple.
Apariencia física:        Edad aparente, complexión, forma del rostro, ojos,
                          cejas, peinado, color/largo cabello, tono de piel,
                          rasgos distintivos.
Vestuario y accesorios:   Prendas específicas, capas, calzado, accesorios fijos,
                          paleta de colores, texturas acordes al estilo.
Expresiones y gestos:     Expresión base, gestos característicos, postura,
                          cómo proyecta los hooks y diálogos.
Ancla de consistencia:    Bloque compacto de 35-60 palabras con rasgos fijos +
                          estilo. Se reutiliza en Escenas y Animación.
Reglas de continuidad:    Lista de elementos que NO deben cambiar entre planos.
Prompt visual final:      descripcion_visual + vestuario + estilo.style_prompt
                          (ensamblado automático, listo para copiar).
```

Al final: **Nota de coherencia grupal** — cómo dialogan visualmente los personajes entre sí y con el estilo elegido.

**Campo editable:** el usuario puede editar cualquier campo. El `prompt_visual_final` se recalcula automáticamente al guardar.

**Botón "Generar imagen de referencia"** (futuro v1.2 — placeholder en v1.1).

---

### Generación con Ollama

El LLM recibe `breakdown.characters`, `version_elegida` y `estilo_data`. Devuelve una ficha completa por personaje en JSON.

### Esquema JSON de personaje completo

```json
{
  "id": "P1",
  "nombre": "Zanahorio",
  "rol": "protagonista",
  "resumen_narrativo": "Joven que descubre la traición de su pareja...",
  "apariencia": {
    "edad_aparente": "25 años",
    "complexion": "atlética",
    "rostro": "redondeado con expresiones muy marcadas",
    "ojos": "grandes, color café oscuro",
    "cabello": "corto, marrón rojizo, con pequeñas hojas verdes en la coronilla",
    "tono_piel": "naranja brillante, acabado cerámico",
    "rasgos_distintivos": "cabeza de zanahoria naranja con hojas verdes"
  },
  "vestuario": {
    "prendas": "camisa polo beige ajustada, pantalón marrón",
    "accesorios": "reloj dorado, cinturón marrón",
    "paleta": ["#FF6B2C", "#8B4513", "#F5DEB3"],
    "texturas": "tela lisa, acabado mate"
  },
  "expresiones": {
    "base": "cejas levemente fruncidas, ligera tensión en la mandíbula",
    "gestos": "aprieta objetos con fuerza cuando está furioso",
    "postura": "espalda recta, hombros tensos en momentos de conflicto"
  },
  "ancla_consistencia": "Personaje 3D Fruta Disney. Cabeza de zanahoria naranja brillante con hojas verdes. Cuerpo humano atlético. Camisa polo beige, pantalón marrón, reloj dorado. Iluminación cálida, acabado cerámico brillante, contrastes marcados.",
  "reglas_continuidad": [
    "Cabeza de zanahoria siempre naranja brillante con hojas verdes",
    "Camisa polo beige en todas las escenas salvo indicación explícita",
    "Reloj dorado visible en muñeca derecha"
  ],
  "prompt_visual_final": "[ancla_consistencia] + [estilo.style_prompt]"
}
```

### Qué guarda
```json
{
  "personajes_completos": [ "...array de fichas completas..." ],
  "personajes_editados": true
}
```

### Pasa al siguiente paso
Siempre → Escenarios

---

## Paso 5 — Escenarios

### Qué ve el usuario
Lista de escenarios únicos extraídos del desglose (agrupando planos con mismo lugar).
Para cada escenario:
- Nombre del lugar
- Descripción visual (editable)
- Prompt de escenario = descripción + estilo.style_prompt
- Botón "Generar imagen de referencia" (futuro)

### Qué guarda
```json
{
  "escenarios": [
    {
      "id": "E1",
      "nombre": "Calle colonial al atardecer",
      "prompt_visual_final": "...",
      "planos_que_lo_usan": [1, 2, 3]
    }
  ]
}
```

### Pasa al siguiente paso
Siempre → Animación

---

## Paso 6 — Animación

### Qué ve el usuario

Vista de revisión y aprobación plano por plano. Cada plano muestra todo ensamblado y listo para copiar al generador de imágenes/video.

**Por cada plano** en `proyecto["breakdown"]["scenes"]`:

```
ESCENA N · titulo · duration_sec s                    [estado: pendiente | generado | aprobado]
─────────────────────────────────────────────────────
Thumbnail del frame original (si existe en disco)     Prompt completo ensamblado:
                                                      [ancla_consistencia de personajes presentes]
                                                      [descripcion_visual del escenario]
                                                      [action del plano]
                                                      [encuadre + estilo.style_prompt]

Personajes: [chip P1] [chip P2]                       [📋 Copiar prompt]
Escenario: nombre del escenario
Encuadre: plano medio · frontal · fija
```

**Ensamblado del prompt completo por plano:**
```python
def ensamblar_prompt_plano(escena, personajes_completos, escenarios, estilo_data):
    # Anclas de personajes presentes
    anclas = [
        p["ancla_consistencia"]
        for p in personajes_completos
        if p["id"] in escena["characters_present"]
    ]
    # Descripción del escenario
    escenario_match = next(
        (e for e in escenarios if escena["escenario"].lower() in e["nombre"].lower()), None
    )
    desc_escenario = escenario_match["descripcion_visual"] if escenario_match else escena["escenario"]

    partes = anclas + [desc_escenario, escena["action"],
                       escena["encuadre"], estilo_data.get("style_prompt","")]
    return "\n\n".join(p.strip() for p in partes if p.strip())
```

**Selector de estado** por plano: `st.selectbox(["pendiente","generado","aprobado"])` → actualiza `proyecto["planos_con_prompts"][i]["estado"]`

**Botón "Generar imagen" (deshabilitado):** placeholder para v1.2.

**Resumen al final:** N planos aprobados / M total · duración total · botón "Continuar a Título →"

### Qué guarda
```json
{
  "planos_con_prompts": [
    {
      "id": 1,
      "prompt_completo": "...",
      "duracion_s": 10,
      "estado": "pendiente"
    }
  ]
}
```

### Pasa al siguiente paso
Siempre → Título/Portada

---

## Paso 7 — Título y Portada

### Qué ve el usuario

Dos columnas:

**Columna izquierda — Opciones de título:**
- Lee `proyecto["l7a_titulos"]` del checkpoint de Ollama (si existe) o genera desde `version_elegida.tesis_central`
- 3 tarjetas de título: cada una con el texto, botón "Elegir este título"
- La elegida se marca con borde azul
- Campo editable debajo para modificar el título elegido
- `st.text_area("Descripción de portada")` editable
- `st.text_area("Hashtags", value="\n".join(hashtags))` editable

**Columna derecha — Mockup 9:16:**
Rectángulo vertical simulando una pantalla de TikTok:
```
┌─────────────────┐
│                 │
│   [preview del  │
│    estilo]      │
│                 │
│  @usuario       │
│  Título aquí    │
│  #hashtag1      │
│  #hashtag2      │
│                 │
│ ♥ 0  💬 0  ➤ 0 │
└─────────────────┘
```
Se actualiza en tiempo real mientras el usuario edita título y hashtags.

**Generación de títulos si no hay `l7a_titulos`:**
Llama a Ollama con la `tesis_central` de la versión elegida y devuelve 3 títulos + descripción + hashtags en JSON estructurado.

### Qué guarda
```json
{
  "titulo_elegido": "...",
  "descripcion_portada": "...",
  "hashtags": ["#drama", "#comedia"]
}
```

### Pasa al siguiente paso
Siempre → Publicación

---

## Paso 8 — Publicación

### Qué ve el usuario

Resumen completo del proyecto en dos secciones:

**Sección 1 — Resumen:**
Métricas en 4 columnas: Estilo · Duración · Escenas · Personajes

**Sección 2 — Kit completo para copiar:**
Tabs con el contenido de cada archivo exportable:
- `guion.md` — guion con diálogos y marcas de tiempo
- `personajes.json` — fichas completas con prompts visuales
- `escenarios.json` — prompts de escenarios
- `planos.json` — prompts plano por plano
- `metadata.json` — título, hashtags, descripción

**Botón "📦 Exportar kit completo (.zip)":**
```python
import zipfile, io

def generar_zip_kit(proyecto):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("guion.md", generar_guion_md(proyecto))
        zf.writestr("personajes.json", json.dumps(proyecto.get("personajes_completos",[]), ensure_ascii=False, indent=2))
        zf.writestr("escenarios.json", json.dumps(proyecto.get("escenarios",[]), ensure_ascii=False, indent=2))
        zf.writestr("planos.json", json.dumps(proyecto.get("planos_con_prompts",[]), ensure_ascii=False, indent=2))
        zf.writestr("metadata.json", json.dumps({
            "titulo": proyecto.get("titulo_elegido",""),
            "descripcion_portada": proyecto.get("descripcion_portada",""),
            "hashtags": proyecto.get("hashtags",[]),
            "estilo": proyecto.get("estilo_id",""),
            "duracion_s": proyecto.get("duracion_s", 72),
            "idioma": proyecto.get("idioma","es-419"),
            "session_id": proyecto.get("session_id",""),
        }, ensure_ascii=False, indent=2))
    buf.seek(0)
    return buf

def generar_guion_md(proyecto):
    lineas = [f"# {proyecto.get('titulo_elegido','Guion')}\n"]
    lineas.append(f"**Estilo:** {proyecto.get('estilo_id','')}  ")
    lineas.append(f"**Duración:** {proyecto.get('duracion_s',72)}s  ")
    lineas.append(f"**Idioma:** {proyecto.get('idioma','es-419')}\n")
    for escena in (proyecto.get("breakdown") or {}).get("scenes", []):
        lineas.append(f"## ESCENA {escena['id']} · {escena['titulo']} ({escena['duration_sec']}s)")
        lineas.append(f"*{escena['action']}*\n")
        for d in escena.get("dialogues", []):
            lineas.append(f"**{d['character_id']}:** {d['text']}\n")
    return "\n".join(lineas)
```

`st.download_button("📦 Exportar kit completo", data=generar_zip_kit(proyecto), file_name=f"kit_{session_id}.zip", mime="application/zip")`

**Botón "✨ Nuevo proyecto"** → `crear_proyecto_nuevo()` + rerun

---

## Reglas de navegación

- El usuario puede volver a cualquier paso anterior sin perder el trabajo
- No puede avanzar al siguiente paso sin completar el actual
- El paso actual se marca con borde azul en la barra de progreso superior
- Los pasos completados muestran ✓ verde
- Los pasos bloqueados están en gris

---

## Arquitectura técnica

### Frontend
- **Framework:** Streamlit (v1.1) → React/Next.js (v1.2 cuando la app crezca)
- **Estado:** `st.session_state` con clave `proyecto` que contiene el dict global
- **Persistencia:** `data/sessions/<session_id>.json` escrito en cada paso

### Backend (ya existe)
- `main.py run` → pipeline completo Ollama
- `ingest_bd.py` → RAG
- `schemas.py` → validación de datos
- `viral_rag.py` → búsqueda de referencias

### Nueva tabla en BD (v1.1)
```sql
CREATE TABLE sesiones_proyecto (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL UNIQUE,
  modo TEXT,
  estilo_id TEXT,
  run_id TEXT,
  motor TEXT DEFAULT 'ollama',
  paso_actual TEXT DEFAULT 'inicio',
  estado_json TEXT,  -- JSON completo del proyecto
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```
