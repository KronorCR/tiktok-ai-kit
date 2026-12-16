"""Add idioma=_detectar_idioma(proyecto) to all _normalizar_desglose callers."""
path = "src/pasos_llm.py"
content = open(path, encoding="utf-8").read()

replacements = [
    # Call site 1: orchestrator single-part
    (
        "                    return _normalizar_desglose(\n"
        "                        _resp.parsed_json,\n"
        "                        version_elegida=proyecto.get(\"version_elegida\"),\n"
        "                        duracion_objetivo_s=_dur_orq,\n"
        "                    )",
        "                    return _normalizar_desglose(\n"
        "                        _resp.parsed_json,\n"
        "                        version_elegida=proyecto.get(\"version_elegida\"),\n"
        "                        duracion_objetivo_s=_dur_orq,\n"
        "                        idioma=_detectar_idioma(proyecto),\n"
        "                    )",
    ),
    # Call site 2: orchestrator multipart
    (
        "                            _bd_i = _normalizar_desglose(\n"
        "                                _resp_i.parsed_json,\n"
        "                                version_elegida=proyecto.get(\"version_elegida\"),\n"
        "                                duracion_objetivo_s=_dur_orq,\n"
        "                            )",
        "                            _bd_i = _normalizar_desglose(\n"
        "                                _resp_i.parsed_json,\n"
        "                                version_elegida=proyecto.get(\"version_elegida\"),\n"
        "                                duracion_objetivo_s=_dur_orq,\n"
        "                                idioma=_detectar_idioma(proyecto),\n"
        "                            )",
    ),
    # Call site 3: Ollama loop
    (
        "            _bd_norm = _normalizar_desglose(crudo, version_elegida=proyecto.get(\"version_elegida\"), duracion_objetivo_s=proyecto.get(\"duracion_s\"))",
        "            _bd_norm = _normalizar_desglose(crudo, version_elegida=proyecto.get(\"version_elegida\"), duracion_objetivo_s=proyecto.get(\"duracion_s\"), idioma=_detectar_idioma(proyecto))",
    ),
    # Call site 4: revisar_desglose_ollama orquestador
    (
        "        return _normalizar_desglose(\n"
        "            crudo,\n"
        "            version_elegida=proyecto.get(\"version_elegida\"),\n"
        "            selected_hook_id=breakdown_actual.get(\"selected_hook_id\"),\n"
        "            duracion_objetivo_s=proyecto.get(\"duracion_s\"),\n"
        "        )",
        "        return _normalizar_desglose(\n"
        "            crudo,\n"
        "            version_elegida=proyecto.get(\"version_elegida\"),\n"
        "            selected_hook_id=breakdown_actual.get(\"selected_hook_id\"),\n"
        "            duracion_objetivo_s=proyecto.get(\"duracion_s\"),\n"
        "            idioma=_detectar_idioma(proyecto),\n"
        "        )",
    ),
    # Call site 5: revisar_desglose_ollama Ollama path
    (
        "    return _normalizar_desglose(\n"
        "        revisado,\n"
        "        version_elegida=proyecto.get(\"version_elegida\"),\n"
        "        selected_hook_id=breakdown_actual.get(\"selected_hook_id\"),\n"
        "        duracion_objetivo_s=proyecto.get(\"duracion_s\"),\n"
        "    )",
        "    return _normalizar_desglose(\n"
        "        revisado,\n"
        "        version_elegida=proyecto.get(\"version_elegida\"),\n"
        "        selected_hook_id=breakdown_actual.get(\"selected_hook_id\"),\n"
        "        duracion_objetivo_s=proyecto.get(\"duracion_s\"),\n"
        "        idioma=_detectar_idioma(proyecto),\n"
        "    )",
    ),
]

for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        print(f"Patched: {old[:60].strip()!r}")
    else:
        print(f"NOT FOUND: {old[:60].strip()!r}")

open(path, "w", encoding="utf-8").write(content)
print("Done")
