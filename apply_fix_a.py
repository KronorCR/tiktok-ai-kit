import sys
from pathlib import Path

file_path = Path("src/llm/steps.py")
content = file_path.read_text(encoding="utf-8")

# Línea exacta a reemplazar (línea 770)
old_text = '        + f"Duración total objetivo: {duracion_s}s. Número de escenas: {num_escenas}.\\n"'

new_text = '''        + f"⚠️ NÚMERO DE ESCENAS OBLIGATORIO: Debes generar EXACTAMENTE {num_escenas} escenas (tolerancia ±1).\\n"
        f"Duración total objetivo: {duracion_s}s. Cada escena debe durar entre 6-8s (ideal 6-7s).\\n"
        f"CRÍTICO: NO generes menos de {max(4, num_escenas - 1)} ni más de {min(36, num_escenas + 1)} escenas.\\n"'''

if old_text in content:
    content = content.replace(old_text, new_text)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Cambio 1/2 aplicado: Prompt de sistema mejorado")
else:
    print("❌ Error: No se encontró la línea exacta en src/llm/steps.py")
    sys.exit(1)

# Segundo cambio: línea ~825 (prompt usuario)
old_text2 = '        + f"Genera el desglose con {num_escenas} escenas cubriendo toda la historia, "'

new_text2 = '''        + f"⚠️ IMPORTANTE: Genera el desglose con EXACTAMENTE {num_escenas} escenas (ni más ni menos, tolerancia ±1). "
        f"Cada escena cubre una parte de la historia. Total: {num_escenas} escenas cubriendo toda la historia, "'''

if old_text2 in content:
    content = content.replace(old_text2, new_text2)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Cambio 2/2 aplicado: Prompt de usuario mejorado")
else:
    print("⚠️ Advertencia: No se encontró el segundo cambio (ya podría estar aplicado)")

print("\\n✅ Fix A completado. Reinicia el servidor para aplicar cambios.")
