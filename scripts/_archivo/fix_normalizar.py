"""Añade respaldo de string->dict en _normalizar_version_dict."""
path = 'src/pipeline_utils.py'
src = open(path, encoding='utf-8').read()

old = "        if not isinstance(p, dict):\n\n            continue"
new = (
    "        if not isinstance(p, dict):\n"
    "            # Respaldo: LLM devolvió string en vez de objeto\n"
    "            nombre_str = str(p).strip() if p else f\"Personaje {p_idx}\"\n"
    "            p = {\n"
    "                \"id\": f\"P{p_idx}\",\n"
    "                \"nombre\": nombre_str,\n"
    "                \"rol\": \"protagonista\" if p_idx == 1 else \"secundario\",\n"
    "                \"rasgo_visual\": \"rasgo distintivo del estilo elegido\",\n"
    "                \"descripcion_completa\": nombre_str,\n"
    "            }"
)

if old in src:
    src = src.replace(old, new, 1)
    open(path, 'w', encoding='utf-8').write(src)
    print("OK")
else:
    print("PATRON NO ENCONTRADO")
    # Buscar variantes
    idx = src.find("if not isinstance(p, dict):")
    print(f"Posicion: {idx}")
    print(repr(src[idx:idx+60]))
