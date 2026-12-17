"""
Inserta llamada a invalidar_desde en los dos puntos de cambio de video
en src/ui/pasos_inicio.py (líneas 1259 y 1625).
"""
import pathlib

path = pathlib.Path(r'C:\ProyectoTikTok\src\ui\pasos_inicio.py')
src = path.read_text(encoding='utf-8')

# Patrón exacto que aparece DOS veces (Ollama y Gemini)
OLD = (
    '        if proyecto.get("video_referencia") != str(ruta_video):\n\n'
    '            proyecto["video_referencia"] = str(ruta_video)\n\n'
    '            guardar_sesion_proyecto(proyecto)'
)
NEW = (
    '        if proyecto.get("video_referencia") != str(ruta_video):\n\n'
    '            # El video cambió: invalidar ficha y todo lo que cuelga de ella\n'
    '            invalidar_desde(proyecto, "inicio")\n\n'
    '            proyecto["video_referencia"] = str(ruta_video)\n\n'
    '            guardar_sesion_proyecto(proyecto)'
)

count = src.count(OLD)
print(f'Found {count} occurrences')
if count != 2:
    raise RuntimeError(f'Expected 2 occurrences, found {count}')

src_new = src.replace(OLD, NEW)
path.write_text(src_new, encoding='utf-8')
print('Done')
