from pathlib import Path

file_path = Path("frontend/js/pasos/paso3-desglose.js")
content = file_path.read_text(encoding="utf-8")

# Eliminar el return duplicado
old_duplicate = """      // ✅ FIX B: _generarDesglose() ya llama render() después de generar
      // No necesitamos continuar renderizando aquí (causa duplicación)
      return;

      // ✅ FIX: Después de generar, _generarDesglose() ya llama render() internamente
      // No necesitamos volver a renderizar aquí
      return;"""

new_single = """      // ✅ FIX B: _generarDesglose() ya llama render() después de generar
      // No necesitamos continuar renderizando aquí (causa duplicación)
      return;"""

content = content.replace(old_duplicate, new_single)
file_path.write_text(content, encoding="utf-8")
print("✅ Duplicación limpiada - Solo un return ahora")
