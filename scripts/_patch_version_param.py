"""Agrega version=proyecto.get('version_elegida') a las llamadas a generar_3_versiones_ollama."""
import pathlib

f = pathlib.Path("src/ui/pasos_inicio.py")
content = f.read_text(encoding="utf-8")

old = '                    modo=proyecto.get("modo"),\n\n                )\n'
new = '                    modo=proyecto.get("modo"),\n\n                    version=proyecto.get("version_elegida"),\n\n                )\n'

n = content.count(old)
print(f"Ocurrencias encontradas: {n}")
content = content.replace(old, new)
f.write_text(content, encoding="utf-8")

n2 = f.read_text(encoding="utf-8").count('version=proyecto.get("version_elegida")')
print(f"Con version= ahora: {n2}")
