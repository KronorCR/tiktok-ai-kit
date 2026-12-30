from pathlib import Path

file_path = Path("frontend/js/pasos/paso3-desglose.js")
content = file_path.read_text(encoding="utf-8")

# Buscar la sección donde carga breakdown y llama render de nuevo
old_code = """    if (!this.breakdown && !this.isGenerating) {
      await this._generarDesglose();
    }
    
    if (this.breakdown) {
      this._renderBreakdown();
    }"""

new_code = """    if (!this.breakdown && !this.isGenerating) {
      await this._generarDesglose();
      // ✅ FIX: Después de generar, _generarDesglose() ya llama render() internamente
      // No necesitamos volver a renderizar aquí
      return;
    }
    
    if (this.breakdown) {
      this._renderBreakdown();
    }"""

if old_code in content:
    content = content.replace(old_code, new_code)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Fix B Fase 2 aplicado: Guard agregado para prevenir doble render")
else:
    print("❌ No se encontró el patrón exacto. Mostrando contexto:")
    lines = content.split("\n")
    for i, line in enumerate(lines[42:52], start=43):
        print(f"{i}: {line}")
