"""Pasar orquestador de personajes por _normalizar_personajes_resultado."""
path = 'src/app_v2.py'
src = open(path, encoding='utf-8').read()

target = 'return personajes, _resp.provider'
idx = src.find(target)
if idx == -1:
    print("No encontrado")
else:
    # Buscar hacia atras el 'if isinstance' que lo precede y reemplazar todo el bloque
    replacement = (
        "characters_base = (\n"
        "                    (proyecto.get(\"breakdown\") or {}).get(\"characters\")\n"
        "                    or (proyecto.get(\"version_elegida\") or {}).get(\"personajes\")\n"
        "                    or []\n"
        "                )\n"
        "                fichas, nota = _normalizar_personajes_resultado(\n"
        "                    _resp.parsed_json,\n"
        "                    characters_base,\n"
        "                    proyecto.get(\"estilo_data\"),\n"
        "                )\n"
        "                if fichas:\n"
        "                    return fichas, nota"
    )
    # Reemplazar desde "if isinstance(_resp.parsed_json, dict):" hasta el return
    block_start = src.rfind('if isinstance(_resp.parsed_json, dict):', 0, idx)
    block_end = idx + len(target)
    old_block = src[block_start:block_end]
    new_block = replacement
    src = src[:block_start] + new_block + src[block_end:]
    open(path, 'w', encoding='utf-8').write(src)
    print(f"OK - bloque reemplazado en pos {block_start}")
