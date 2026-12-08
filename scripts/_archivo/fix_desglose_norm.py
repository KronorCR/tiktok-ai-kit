"""Pasar _resp.parsed_json por _normalizar_desglose en la ruta del orquestador."""
path = 'src/app_v2.py'
src = open(path, encoding='utf-8').read()

# Buscar la posicion exacta y reemplazar solo ese return
target = 'return _resp.parsed_json'
idx = src.find(target)
if idx == -1:
    print("No encontrado")
else:
    replacement = (
        "return _normalizar_desglose(\n"
        "                    _resp.parsed_json,\n"
        "                    version_elegida=proyecto.get(\"version_elegida\"),\n"
        "                )"
    )
    src = src[:idx] + replacement + src[idx + len(target):]
    open(path, 'w', encoding='utf-8').write(src)
    print("OK - reemplazado en posicion", idx)
