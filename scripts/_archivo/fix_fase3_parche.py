"""
Mini-parche fase 3:
1. has_cta: quitar de scenes[*] y ponerlo en raiz de SCHEMA_DESGLOSE
2. nota_coherencia_grupal: quitar de personajes[*] y ponerlo en raiz de SCHEMA_PERSONAJES
3. SCHEMA_3_VERSIONES: quitar $defs/$ref, usar schema plano para todos los proveedores
"""
path = 'src/llm/steps.py'
src = open(path, encoding='utf-8').read()

# ---- 1. has_cta: quitar de scenes[*].properties y required ----
# Quitar del properties de scenes
src = src.replace(
    '                "has_cta":            {"type": "boolean"},\n'
    '                "dialogues":',
    '                "dialogues":',
    1
)
# Quitar de required de scenes
src = src.replace(
    '"required": ["id","titulo","duration_sec","characters_present","action","dialogues","has_cta"],',
    '"required": ["id","titulo","duration_sec","characters_present","action","dialogues"],',
    1
)
# Añadir has_cta en la raiz, justo antes de required de SCHEMA_DESGLOSE
src = src.replace(
    '        "selected_hook_id": {"type": "string"},\n'
    '        "total_seconds":    {"type": "integer"},\n'
    '    },\n'
    '    "required": ["characters","hooks","scenes","selected_hook_id","total_seconds"],',
    '        "selected_hook_id": {"type": "string"},\n'
    '        "total_seconds":    {"type": "integer"},\n'
    '        "has_cta":          {"type": "boolean"},\n'
    '    },\n'
    '    "required": ["characters","hooks","scenes","selected_hook_id","total_seconds","has_cta"],',
    1
)

# ---- 2. nota_coherencia_grupal: quitar de personajes[*] y poner en raiz ----
src = src.replace(
    '                "paleta_colores":      {"type": "string"},\n'
    '                "nota_coherencia_grupal": {"type": "string"},\n'
    '                "reglas_continuidad":',
    '                "paleta_colores":      {"type": "string"},\n'
    '                "reglas_continuidad":',
    1
)
# Añadir nota_coherencia_grupal en la raiz de SCHEMA_PERSONAJES, antes de required
src = src.replace(
    '    "required": ["personajes"],\n',
    '        "nota_coherencia_grupal": {"type": "string"},\n'
    '    },\n'
    '    "required": ["personajes", "nota_coherencia_grupal"],\n',
    1
)

# ---- 3. SCHEMA_3_VERSIONES: reemplazar $defs/$ref por schema plano ----
old_schema = '''\
SCHEMA_3_VERSIONES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": {"$ref": "#/$defs/Version"},
        "version_2": {"$ref": "#/$defs/Version"},
        "version_3": {"$ref": "#/$defs/Version"},
    },
    "required": ["version_1", "version_2", "version_3"],
    "$defs": {
        "Version": {
            "type": "object",
            "properties": {
                "titulo":        {"type": "string"},
                "angulo":        {"type": "string"},
                "personajes":    {"type": "array", "items": {
                    "type": "object",
                    "properties": {
                        "id":                  {"type": "string"},
                        "nombre":              {"type": "string"},
                        "rol":                 {"type": "string"},
                        "rasgo_visual":        {"type": "string"},
                        "descripcion_completa":{"type": "string"},
                    },
                    "required": ["id", "nombre", "rol", "rasgo_visual", "descripcion_completa"],
                }},
                "sinopsis":      {"type": "string"},
                "gancho_final":  {"type": "string"},
                "tesis_central": {"type": "string"},
                "hook_categoria":{"type": "string"},
                "source":        {"type": "string"},
            },
            "required": ["titulo", "angulo", "personajes", "sinopsis", "gancho_final", "tesis_central"],
        }
    },
}'''

new_schema = '''\
# Schema plano sin $defs (compatible con Groq json_object, Gemini y Ollama 0.6.x)
SCHEMA_3_VERSIONES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": _VERSION_ITEM,
        "version_2": _VERSION_ITEM,
        "version_3": _VERSION_ITEM,
    },
    "required": ["version_1", "version_2", "version_3"],
}'''

if old_schema in src:
    src = src.replace(old_schema, new_schema, 1)
    print("SCHEMA_3_VERSIONES reemplazado OK")
else:
    print("SCHEMA_3_VERSIONES patron no encontrado -- revisar manualmente")

open(path, 'w', encoding='utf-8').write(src)
print("steps.py escrito OK")
