"""
Bloque 2b y 2c en steps.py:
  - hooks[*].dialogues: list[str] -> list[{character_id, text}]
  - agregar has_cta a scenes
  - SCHEMA_PERSONAJES: apariencia_fisica -> apariencia, añadir paleta_colores y nota_coherencia_grupal
"""
path = 'src/llm/steps.py'
src = open(path, encoding='utf-8').read()

# --- 2b: hooks dialogues: array de strings -> array de objetos ---
old_hooks_dlg = '"dialogues":     {"type": "array", "items": {"type": "string"}},'
new_hooks_dlg = (
    '"dialogues": {"type": "array", "items": {'
    '"type": "object", '
    '"properties": {"character_id": {"type": "string"}, "text": {"type": "string"}}, '
    '"required": ["character_id", "text"]}},'
)
assert old_hooks_dlg in src, f"hooks dialogues patron no encontrado"
src = src.replace(old_hooks_dlg, new_hooks_dlg, 1)

# --- 2b: añadir has_cta a scenes required ---
old_scenes_req = '"required": ["id","titulo","duration_sec","characters_present","action","dialogues"],'
new_scenes_req = '"required": ["id","titulo","duration_sec","characters_present","action","dialogues","has_cta"],'
# Primero añadir has_cta al properties de scenes, justo antes de dialogues
old_scenes_prop = '                "dialogues":          {"type": "array","items":{'
new_scenes_prop = (
    '                "has_cta":            {"type": "boolean"},\n'
    '                "dialogues":          {"type": "array","items":{'
)
assert old_scenes_prop in src, "scenes properties patron no encontrado"
src = src.replace(old_scenes_prop, new_scenes_prop, 1)
assert old_scenes_req in src, "scenes required patron no encontrado"
src = src.replace(old_scenes_req, new_scenes_req, 1)

# --- 2c: SCHEMA_PERSONAJES: apariencia_fisica -> apariencia ---
src = src.replace(
    '"apariencia_fisica":   {"type": "string"},',
    '"apariencia":          {"type": "string"},',
    1,
)

# --- 2c: añadir paleta_colores y nota_coherencia_grupal antes de reglas_continuidad ---
old_pnj_field = '                "reglas_continuidad":  {"type": "array","items":{"type":"string"}},'
new_pnj_field = (
    '                "paleta_colores":      {"type": "string"},\n'
    '                "nota_coherencia_grupal": {"type": "string"},\n'
    '                "reglas_continuidad":  {"type": "array","items":{"type":"string"}},'
)
assert old_pnj_field in src, "personajes campo patron no encontrado"
src = src.replace(old_pnj_field, new_pnj_field, 1)

open(path, 'w', encoding='utf-8').write(src)
print("OK")
