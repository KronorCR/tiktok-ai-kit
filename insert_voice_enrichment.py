"""Script temporal para insertar enriquecimiento de voz en pasos_llm.py"""

lines = open('src/pasos_llm.py', 'r', encoding='utf-8').readlines()

# Encontrar línea 2170 (return fichas, nota del bypass Ollama)
for i, line in enumerate(lines):
    if i == 2169 and 'return fichas, nota' in line:
        # Insertar enriquecimiento antes del return
        indent = ' ' * 12
        new_lines = [
            f'{indent}# Enriquecer perfiles de voz (bypass de Ollama)\n',
            f'{indent}try:\n',
            f'{indent}    from voice_profiles import enriquecer_voces_proyecto\n',
            f'{indent}    _proyecto_temp = {{"personajes_completos": fichas, "idioma": proyecto.get("idioma")}}\n',
            f'{indent}    enriquecer_voces_proyecto(_proyecto_temp, forzar=False)\n',
            f'{indent}    fichas = _proyecto_temp["personajes_completos"]\n',
            f'{indent}except Exception:  # noqa: BLE001\n',
            f'{indent}    pass\n',
            f'{indent}\n',
        ]
        lines[i:i] = new_lines
        print(f'✓ Insertado en línea {i+1} (antes de return fichas, nota)')
        break

open('src/pasos_llm.py', 'w', encoding='utf-8').writelines(lines)
print('✓ Archivo actualizado')
