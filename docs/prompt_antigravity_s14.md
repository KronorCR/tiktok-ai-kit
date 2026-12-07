# Prompt para Antigravity — S14: Desglose + Personajes + Escenarios

> Adjunta estos archivos antes de empezar:
> 1. `C:\ProyectoTikTok\PROGRESS.md`
> 2. `C:\ProyectoTikTok\docs\SPEC_UI_V2.md`
> 3. `C:\ProyectoTikTok\src\app_v2.py` (lo que ya existe)

---

Soy el desarrollador del TikTok AI Kit. Lee los tres archivos adjuntos completos antes de escribir una sola línea.

Lo que ya está hecho en `app_v2.py`: Paso 0 (Inicio), Paso 1 (Estilo), Paso 2 (Historia con tabs Ollama/Gemini, grid 2×2 de versiones). No toques nada de lo que ya funciona.

**Tu tarea: agregar los Pasos 3, 4 y 5 a `app_v2.py`.**

---

## PASO 3 — Desglose (`_render_paso_3_desglose`)

Genera el desglose escena por escena a partir de `proyecto["version_elegida"]` y `proyecto["estilo_data"]`.

### Generación con Ollama

Llama a `ollama.chat` con `qwen3:4b` usando schema JSON estructurado (sin `$defs` ni `$ref` — Ollama 0.6.x no los soporta).

El schema que debe devolver el LLM:

```python
SCHEMA_DESGLOSE = {
    "type": "object",
    "properties": {
        "characters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "nombre": {"type": "string"},
                    "rasgo": {"type": "string"},
                    "rol": {"type": "string", "enum": ["protagonista","antagonista","secundario","narrador"]},
                    "edad_aparente": {"type": "string"}
                },
                "required": ["id","nombre","rasgo","rol","edad_aparente"]
            }
        },
        "hooks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "categoria": {"type": "string"},
                    "texto_preview": {"type": "string"},
                    "dialogues": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "character_id": {"type": "string"},
                                "text": {"type": "string"}
                            },
                            "required": ["character_id","text"]
                        }
                    }
                },
                "required": ["id","categoria","texto_preview","dialogues"]
            }
        },
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "titulo": {"type": "string"},
                    "duration_sec": {"type": "integer"},
                    "characters_present": {"type": "array", "items": {"type": "string"}},
                    "action": {"type": "string"},
                    "encuadre": {"type": "string"},
                    "escenario": {"type": "string"},
                    "dialogues": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "character_id": {"type": "string"},
                                "text": {"type": "string"}
                            },
                            "required": ["character_id","text"]
                        }
                    }
                },
                "required": ["id","titulo","duration_sec","characters_present","action","encuadre","escenario","dialogues"]
            }
        },
        "has_cta": {"type": "boolean"},
        "total_seconds": {"type": "integer"}
    },
    "required": ["characters","hooks","scenes","has_cta","total_seconds"]
}
```

### UI del Paso 3

**Bloque 1 — Tus personajes:**
Row de tarjetas compactas (una columna por personaje): nombre grande, rasgo en badge de color, rol y edad. Aviso al final: "¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al final."

**Bloque 2 — Selector de HOOK (arriba de las escenas):**
3 tarjetas horizontales con `categoria` como título, `texto_preview` como cuerpo y botón "Elegir". La elegida tiene borde azul. Al elegir, actualiza `breakdown["selected_hook_id"]` y reemplaza los diálogos de `scenes[0]`. Aviso visual: "Se actualizó el diálogo de la Escena 1."

**Bloque 3 — Tarjetas de escena:**
Una tarjeta por escena con `st.expander(f"ESCENA {id} · {titulo} · {duration_sec}s")`:
- Chips de personajes presentes
- `action` como texto descriptivo
- Diálogos: por cada diálogo un `st.text_area` editable con label `f"{character_id}:"`. Al editar, actualiza `proyecto["breakdown"]["scenes"][i]["dialogues"][j]["text"]`

**Bloque 4 — Cierre:**
- CTA: `st.toggle("¿Tiene llamado a la acción al final?", value=breakdown["has_cta"])`
- Resumen: `Escena 1 → Escena 2 → ... → Escena N · {total_seconds}s total`
- Caja de correcciones: `st.text_area("¿Algo que corregir?")` + botón "Revisar desglose" → llama a Ollama con el breakdown actual + el texto de corrección + instrucción explícita de conservar lo no mencionado

**Guardado:**
```python
proyecto["breakdown"] = breakdown_dict
proyecto["breakdown_editado"] = True
guardar_sesion_proyecto(proyecto)
```

---

## PASO 4 — Personajes (`_render_paso_4_personajes`)

Genera fichas completas de personajes a partir de `proyecto["breakdown"]["characters"]` y `proyecto["estilo_data"]`.

### Generación con Ollama

Schema de salida (un objeto por personaje, array de N personajes):

```python
SCHEMA_PERSONAJES = {
    "type": "object",
    "properties": {
        "personajes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "nombre": {"type": "string"},
                    "rol": {"type": "string"},
                    "resumen_narrativo": {"type": "string"},
                    "apariencia": {"type": "string"},
                    "vestuario": {"type": "string"},
                    "paleta_colores": {"type": "string"},
                    "expresiones": {"type": "string"},
                    "ancla_consistencia": {"type": "string"},
                    "reglas_continuidad": {"type": "array", "items": {"type": "string"}},
                    "prompt_visual_final": {"type": "string"}
                },
                "required": ["id","nombre","rol","resumen_narrativo","apariencia","vestuario","expresiones","ancla_consistencia","reglas_continuidad","prompt_visual_final"]
            }
        },
        "nota_coherencia_grupal": {"type": "string"}
    },
    "required": ["personajes","nota_coherencia_grupal"]
}
```

El `prompt_visual_final` se ensambla automáticamente:
```python
prompt_visual_final = f"{ancla_consistencia}\n\n{estilo_data.get('style_prompt', '')}"
```

### UI del Paso 4

**Una ficha por personaje** en un `st.expander(f"{nombre} — {rol}", expanded=True)`:

Dos columnas:
- **Columna izquierda (placeholder imagen):** rectángulo con gradiente de color de la categoría del estilo + ícono grande + nombre. Botón "Generar imagen de referencia (próximamente)" deshabilitado.
- **Columna derecha (campos editables):**
  - `st.text_area("Resumen narrativo", ...)` 
  - `st.text_area("Apariencia física", ...)`
  - `st.text_area("Vestuario y accesorios", ...)`
  - `st.text_area("Expresiones y gestos", ...)`
  - `st.text_area("Ancla de consistencia (35-60 palabras)", ...)`
  - `st.text_area("Reglas de continuidad", value="\n".join(reglas), ...)`
  - `st.text_area("🎯 Prompt visual final (listo para copiar)", value=prompt_visual_final, height=120)` + botón "📋 Copiar"

Al editar el `ancla_consistencia`, recalcula `prompt_visual_final` automáticamente.

**Al final de todas las fichas:**
`st.info(nota_coherencia_grupal)` con ícono 🎨

**Botón "Guardar personajes"** → guarda en `proyecto["personajes_completos"]`

---

## PASO 5 — Escenarios (`_render_paso_5_escenarios`)

Extrae escenarios únicos de `proyecto["breakdown"]["scenes"]` agrupando por `escenario`.

### Lógica de extracción (sin LLM)

```python
def extraer_escenarios_unicos(scenes):
    vistos = {}
    for escena in scenes:
        key = escena["escenario"].strip().lower()
        if key not in vistos:
            vistos[key] = {
                "id": f"E{len(vistos)+1}",
                "nombre": escena["escenario"],
                "descripcion_visual": escena.get("action",""),
                "prompt_visual_final": "",
                "planos_que_lo_usan": []
            }
        vistos[key]["planos_que_lo_usan"].append(escena["id"])
    return list(vistos.values())
```

Ensamblado del prompt:
```python
prompt_visual_final = f"{descripcion_visual}\n\n{estilo_data.get('style_prompt','')}"
```

### UI del Paso 5

Una tarjeta por escenario en `st.container(border=True)`:
- Nombre del escenario como título
- Chips de planos que lo usan (ej. "Escena 1" "Escena 3")
- `st.text_area("Descripción visual", ...)` editable
- `st.text_area("🎯 Prompt visual final", value=prompt_visual_final, height=100)` + botón "📋 Copiar"
- Placeholder imagen: mismo gradiente que los personajes pero con ícono 🏛️

**Botón "Guardar escenarios"** → guarda en `proyecto["escenarios"]`

---

## Reglas técnicas para los 3 pasos

1. Cada render function recibe `proyecto: dict` y lo modifica en place antes de llamar `guardar_sesion_proyecto(proyecto)`
2. Si el dato ya existe en `proyecto` (el usuario ya generó antes), renderizarlo directamente sin llamar a Ollama de nuevo. Botón secundario "Regenerar" para volver a llamar.
3. La generación con Ollama usa `_ollama_chat_con_timeout` que ya existe en `app_v2.py`
4. Spinner con `st.status(...)` durante la generación
5. Los 3 pasos deben aparecer en la barra de progreso superior (ya existe `_render_barra_progreso`)
6. Actualizar `PASOS_FLUJO` para que `desglose`, `personajes` y `escenarios` tengan `"implementado": True`
7. Actualizar `validar_paso_completo` para los nuevos pasos:
   - `desglose`: requiere `proyecto.get("breakdown")` con `scenes` no vacío
   - `personajes`: requiere `proyecto.get("personajes_completos")` no vacío
   - `escenarios`: requiere `proyecto.get("escenarios")` no vacío

---

## Entrega esperada

Dime exactamente qué funciones agregaste y en qué línea de `app_v2.py`. No necesito el archivo completo — solo los bloques nuevos que agregaste, claramente delimitados con comentarios `# --- NUEVO PASO 3 ---`, `# --- NUEVO PASO 4 ---`, `# --- NUEVO PASO 5 ---`.
