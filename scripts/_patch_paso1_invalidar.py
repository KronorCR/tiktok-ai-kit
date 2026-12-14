"""Patch pasos_inicio.py: add invalidar_desde call in Paso 1 video change (both paths)."""
import sys

path = "src/ui/pasos_inicio.py"
content = open(path, encoding="utf-8").read()

old = (
    '        if proyecto.get("video_referencia") != str(ruta_video):\n'
    "\n"
    '            proyecto["video_referencia"] = str(ruta_video)\n'
    "\n"
    "            guardar_sesion_proyecto(proyecto)\n"
    "\n"
    '        st.success(f"Video guardado en `{ruta_video}`")'
)

new = (
    '        if proyecto.get("video_referencia") != str(ruta_video):\n'
    "\n"
    "            invalidar_desde(proyecto, \"inicio\")\n"
    "\n"
    '            proyecto["video_referencia"] = str(ruta_video)\n'
    "\n"
    "            guardar_sesion_proyecto(proyecto)\n"
    "\n"
    '        st.success(f"Video guardado en `{ruta_video}`")'
)

count = content.count(old)
print(f"Pattern occurrences: {count}")
if count == 0:
    print("ERROR: pattern not found")
    sys.exit(1)

content = content.replace(old, new)
open(path, "w", encoding="utf-8").write(content)
print(f"Patched {count} occurrence(s)")
