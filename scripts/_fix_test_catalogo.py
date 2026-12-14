"""Fix test_catalogo.py: replace _cargar_catalogo()/_all_estilos() with _estilos()."""
path = "tests/test_catalogo.py"
content = open(path, encoding="utf-8").read()

content = content.replace("_cargar_catalogo()\n    sin_policy = [e[\"id\"] for e in _all_estilos()",
                           "sin_policy = [e[\"id\"] for e in _estilos()")
content = content.replace("_cargar_catalogo()\n    invalidos = [\n        f\"{e['id']}: {e['veo'].get('camera_policy')!r}\"\n        for e in _all_estilos()",
                           "invalidos = [\n        f\"{e['id']}: {e['veo'].get('camera_policy')!r}\"\n        for e in _estilos()")
content = content.replace("_cargar_catalogo()\n    errores = []\n    for e in _all_estilos()",
                           "errores = []\n    for e in _estilos()")
content = content.replace("_cargar_catalogo()\n    for e in _all_estilos():",
                           "for e in _estilos():")
content = content.replace("_cargar_catalogo()\n    fuera = []\n    for e in _all_estilos()",
                           "fuera = []\n    for e in _estilos()")
# Remove the _all_estilos alias at the end
content = content.rstrip()
if "\ndef _all_estilos() -> list:" in content:
    idx = content.index("\ndef _all_estilos() -> list:")
    content = content[:idx] + "\n"

open(path, "w", encoding="utf-8").write(content)
print("Fixed")
