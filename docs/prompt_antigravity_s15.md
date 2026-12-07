# Prompt para Antigravity — S15: Animación + Título/Portada + Publicación

> Adjunta estos archivos antes de empezar:
> 1. `C:\ProyectoTikTok\PROGRESS.md`
> 2. `C:\ProyectoTikTok\docs\SPEC_UI_V2.md`
> 3. `C:\ProyectoTikTok\src\app_v2.py` (lo que ya existe — Pasos 0-5)

---

Soy el desarrollador del TikTok AI Kit. Lee los tres archivos adjuntos completos antes de escribir código.

Los Pasos 0-5 ya están implementados y con tests pasando. No toques nada de lo que ya funciona.

**Tu tarea: agregar los Pasos 6, 7 y 8 a `app_v2.py`.**

---

## PASO 6 — Animación (`_render_paso_6_animacion`)

### Lógica de ensamblado (sin LLM)

```python
def ensamblar_prompt_plano(escena: dict, personajes_completos: list, escenarios: list, estilo_data: dict) -> str:
    anclas = [
        p["ancla_consistencia"]
        for p in personajes_completos
        if p["id"] in escena.get("characters_present", [])
    ]
    escenario_match = next(
        (e for e in escenarios if escena.get("escenario","").lower() in e["nombre"].lower()), None
    )
    desc_escenario = escenario_match["descripcion_visual"] if escenario_match else escena.get("escenario","")
    partes = anclas + [desc_escenario, escena.get("action",""), escena.get("encuadre",""), estilo_data.get("style_prompt","")]
    return "\n\n".join(p.strip() for p in partes if p.strip())

def construir_planos_con_prompts(proyecto: dict) -> list:
    scenes = (proyecto.get("breakdown") or {}).get("scenes", [])
    personajes = proyecto.get("personajes_completos") or []
    escenarios = proyecto.get("escenarios") or []
    estilo_data = proyecto.get("estilo_data") or {}
    return [
        {
            "id": s["id"],
            "titulo": s.get("titulo",""),
            "prompt_completo": ensamblar_prompt_plano(s, personajes, escenarios, estilo_data),
            "duracion_s": s.get("duration_sec", 6),
            "estado": "pendiente",
            "characters_present": s.get("characters_present", []),
            "escenario": s.get("escenario",""),
            "encuadre": s.get("encuadre",""),
        }
        for s in scenes
    ]
```

### UI del Paso 6

Genera los planos automáticamente al entrar (sin llamar a Ollama). Si ya existen en `proyecto["planos_con_prompts"]`, los muestra directamente.

**Por cada plano** en `st.expander(f"ESCENA {id} · {titulo} · {duracion_s}s", expanded=False)`:

Dos columnas (40% / 60%):

**Columna izquierda:**
- Thumbnail del frame original si existe en `data/preprocessed/<video_stem>/frames/frame_NNNN.jpg` (el que tiene timestamp más cercano al inicio del plano)
- Si no existe: placeholder con gradiente + número de escena grande
- Chips de personajes presentes
- `st.caption(f"Escenario: {escenario}")` y `st.caption(f"Encuadre: {encuadre}")`

**Columna derecha:**
- `st.text_area("🎯 Prompt completo", value=prompt_completo, height=160, key=f"prompt_plano_{id}")` editable
- Botón "📋 Copiar" (usa `copiar_al_portapapeles` que ya existe)
- `st.selectbox("Estado", ["pendiente","generado","aprobado"], key=f"estado_plano_{id}")` → actualiza `proyecto["planos_con_prompts"][i]["estado"]`
- Botón "🎨 Generar imagen (próximamente)" deshabilitado

**Resumen al final:**
```python
aprobados = sum(1 for p in planos if p["estado"] == "aprobado")
total_s = sum(p["duracion_s"] for p in planos)
st.metric("Planos aprobados", f"{aprobados}/{len(planos)}")
st.metric("Duración total", f"{total_s}s")
```

**Botón "Guardar y continuar →"** → guarda `proyecto["planos_con_prompts"]` y avanza a paso 7.

**Validación del paso:** `proyecto.get("planos_con_prompts")` no vacío.

---

## PASO 7 — Título y Portada (`_render_paso_7_titulo_portada`)

### Generación de títulos

Primero busca títulos en el checkpoint de Ollama:
```python
cp = leer_checkpoint(proyecto.get("run_id",""))  # función ya existe
titulos_cp = cp.get("titulos", {})
```

Si no hay checkpoint o está vacío, genera con Ollama usando este schema:
```python
SCHEMA_TITULOS = {
    "type": "object",
    "properties": {
        "titulo_1": {"type": "string"},
        "titulo_2": {"type": "string"},
        "titulo_3": {"type": "string"},
        "descripcion_portada": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["titulo_1","titulo_2","titulo_3","descripcion_portada","hashtags"]
}
```

Prompt al LLM: `tesis_central` + `estilo_data["nombre"]` + `idioma` del proyecto.

### UI del Paso 7

Dos columnas (55% / 45%):

**Columna izquierda:**

`st.markdown("### Elige un título")`

3 tarjetas de título (`st.container(border=True)`):
- Texto del título como `st.markdown(f"**{titulo_n}**")`
- Botón "Elegir este título" → `proyecto["titulo_elegido"] = titulo_n` + `st.rerun()`
- La elegida tiene `border=True` con color azul via markdown HTML

```python
titulo_elegido_key = st.session_state.get("titulo_editado", proyecto.get("titulo_elegido",""))
st.text_input("✏️ Editar título elegido", value=titulo_elegido_key, key="titulo_editado")
st.text_area("Descripción de portada", value=proyecto.get("descripcion_portada",""), key="desc_portada_input", height=80)
hashtags_txt = st.text_area("Hashtags (uno por línea)", value="\n".join(proyecto.get("hashtags",[])), key="hashtags_input", height=80)
```

**Columna derecha — Mockup TikTok 9:16:**

```python
titulo_preview = st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido","Tu título aquí")
hashtags_preview = [h.strip() for h in hashtags_txt.split("\n") if h.strip()][:5]
estilo_icono = _ESTILO_ICONOS.get(proyecto.get("estilo_id",""), "🎬")  # dict ya existe en app_v2

st.markdown(f"""
<div style="
    width:200px; height:355px; background:#000; border-radius:12px;
    margin:0 auto; position:relative; overflow:hidden;
    display:flex; flex-direction:column; justify-content:flex-end;
    padding:12px; box-shadow:0 4px 20px rgba(0,0,0,0.5);
">
    <div style="font-size:48px;text-align:center;position:absolute;top:40%;left:50%;transform:translate(-50%,-50%)">{estilo_icono}</div>
    <div style="color:#fff;font-size:12px;opacity:0.7;margin-bottom:4px">@usuario</div>
    <div style="color:#fff;font-weight:700;font-size:13px;margin-bottom:6px;line-height:1.3">{titulo_preview[:80]}</div>
    <div style="color:#fff;font-size:11px;opacity:0.85">{" ".join(hashtags_preview)}</div>
    <div style="display:flex;justify-content:space-around;margin-top:8px;color:#fff;font-size:11px">
        <span>♥ 0</span><span>💬 0</span><span>➤ 0</span>
    </div>
</div>
""", unsafe_allow_html=True)
```

**Botón "Guardar y continuar →":**
```python
proyecto["titulo_elegido"] = st.session_state.get("titulo_editado", titulo_elegido_key)
proyecto["descripcion_portada"] = st.session_state.get("desc_portada_input","")
proyecto["hashtags"] = [h.strip() for h in st.session_state.get("hashtags_input","").split("\n") if h.strip()]
```

**Validación del paso:** `proyecto.get("titulo_elegido")` no vacío.

---

## PASO 8 — Publicación (`_render_paso_8_publicacion`)

### Helpers de exportación

```python
import io, zipfile

def generar_guion_md(proyecto: dict) -> str:
    titulo = proyecto.get("titulo_elegido") or "Guion"
    lineas = [
        f"# {titulo}\n",
        f"**Estilo:** {proyecto.get('estilo_id','')}  ",
        f"**Duración:** {proyecto.get('duracion_s', proyecto.get('breakdown',{}).get('total_seconds',72))}s  ",
        f"**Idioma:** {proyecto.get('idioma','es-419')}\n",
        f"---\n",
        f"**Tesis:** {(proyecto.get('version_elegida') or {}).get('tesis_central','')}\n",
    ]
    for escena in (proyecto.get("breakdown") or {}).get("scenes", []):
        lineas.append(f"\n## ESCENA {escena['id']} · {escena.get('titulo','')} ({escena.get('duration_sec',0)}s)")
        lineas.append(f"*{escena.get('action','')}*\n")
        for d in escena.get("dialogues", []):
            lineas.append(f"**{d['character_id']}:** {d['text']}\n")
    return "\n".join(lineas)

def generar_zip_kit(proyecto: dict) -> io.BytesIO:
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
```

### UI del Paso 8

**Sección 1 — Resumen en 4 métricas:**
```python
c1, c2, c3, c4 = st.columns(4)
c1.metric("Estilo", proyecto.get("estilo_id","—"))
c2.metric("Duración", f"{proyecto.get('duracion_s',72)}s")
c3.metric("Escenas", str(len((proyecto.get("breakdown") or {}).get("scenes",[]))))
c4.metric("Personajes", str(len(proyecto.get("personajes_completos") or [])))
```

**Sección 2 — Kit completo:**
Tabs con `st.tabs(["📝 Guion", "👤 Personajes", "🏛️ Escenarios", "🎬 Planos", "📋 Metadata"])`:
- Cada tab muestra el contenido en `st.code(contenido, language="markdown"/"json")` con botón "📋 Copiar"
- Tab Guion: `generar_guion_md(proyecto)`
- Tab Personajes: `json.dumps(proyecto.get("personajes_completos",[]), ensure_ascii=False, indent=2)`
- Tab Escenarios: `json.dumps(proyecto.get("escenarios",[]), ensure_ascii=False, indent=2)`
- Tab Planos: `json.dumps(proyecto.get("planos_con_prompts",[]), ensure_ascii=False, indent=2)`
- Tab Metadata: `json.dumps({titulo, descripcion_portada, hashtags, estilo, duracion_s, idioma}, ensure_ascii=False, indent=2)`

**Botón de descarga:**
```python
zip_buf = generar_zip_kit(proyecto)
sid = proyecto.get("session_id","kit")
st.download_button(
    "📦 Exportar kit completo (.zip)",
    data=zip_buf,
    file_name=f"kit_{sid}.zip",
    mime="application/zip",
    type="primary",
    use_container_width=True,
)
```

**Botón "✨ Nuevo proyecto":**
```python
if st.button("✨ Nuevo proyecto", use_container_width=True):
    nuevo = crear_proyecto_nuevo()
    st.session_state["proyecto"] = nuevo
    _limpiar_claves_ui_sesion()
    guardar_sesion_proyecto(nuevo)
    st.rerun()
```

**Validación del paso:** siempre True (es el último paso).

---

## Reglas técnicas para los 3 pasos

1. Paso 6 no llama a Ollama — ensamblado local con `construir_planos_con_prompts`
2. Paso 7 llama a Ollama solo si no hay títulos en el checkpoint; usar `_ollama_chat_con_timeout` existente
3. Paso 8 no llama a Ollama — solo lectura y exportación
4. Actualizar `PASOS_FLUJO` para que `animacion`, `titulo_portada` y `publicacion` tengan `"implementado": True`
5. Actualizar `validar_paso_completo`:
   - `animacion`: `proyecto.get("planos_con_prompts")` no vacío
   - `titulo_portada`: `proyecto.get("titulo_elegido")` no vacío
   - `publicacion`: siempre `True`
6. Agregar `generar_zip_kit` y `generar_guion_md` como funciones del módulo (no dentro de `_render_`)
7. Los `import io, zipfile` van al bloque de imports del archivo

---

## Tests esperados (`tests/test_app_v2.py` — agrega a los existentes)

1. `test_ensamblar_prompt_plano`: verifica que ancla + escenario + action + style_prompt aparecen en el resultado
2. `test_construir_planos_con_prompts`: con un breakdown de 3 escenas devuelve 3 planos con `estado="pendiente"`
3. `test_generar_guion_md`: el markdown generado contiene el título y los diálogos de las escenas
4. `test_generar_zip_kit`: el ZIP contiene exactamente los 5 archivos esperados
5. `test_validar_paso_publicacion`: siempre devuelve True

---

## Entrega esperada

Solo los bloques nuevos claramente delimitados:
- `# --- NUEVO PASO 6 ---`
- `# --- NUEVO PASO 7 ---`
- `# --- NUEVO PASO 8 ---`
- Los imports nuevos (`io`, `zipfile`) si no están ya
- Las 2 funciones de helper (`generar_guion_md`, `generar_zip_kit`)
- Los cambios a `PASOS_FLUJO` y `validar_paso_completo`
- Los 5 tests nuevos para `tests/test_app_v2.py`
