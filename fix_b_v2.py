from pathlib import Path

file_path = Path("frontend/js/pasos/paso3-desglose.js")
content = file_path.read_text(encoding="utf-8")

# Buscar el patrón actual con los debug logs
old_pattern = """    if (!this.breakdown && !this.isGenerating) {
      await this._generarDesglose();
    }
    
    if (this.breakdown) {
      this._renderBreakdown();
    }"""

new_pattern = """    if (!this.breakdown && !this.isGenerating) {
      await this._generarDesglose();
      // ✅ FIX B: _generarDesglose() ya llama render() después de generar
      // No necesitamos continuar renderizando aquí (causa duplicación)
      return;
    }
    
    if (this.breakdown) {
      this._renderBreakdown();
    }"""

if old_pattern in content:
    content = content.replace(old_pattern, new_pattern)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Fix B Fase 2 aplicado exitosamente")
    print("   - Agregado return después de _generarDesglose()")
    print("   - Previene segunda llamada a render()")
else:
    # Intentar encontrar las líneas individualmente
    if "await this._generarDesglose();" in content:
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if "await this._generarDesglose();" in line:
                # Verificar si ya tiene el return
                if i + 1 < len(lines) and "return;" in lines[i + 1]:
                    print("⚠️ Fix ya aplicado previamente")
                else:
                    # Insertar return después
                    indent = "      "  # 6 espacios
                    comment = f"{indent}// ✅ FIX B: _generarDesglose() ya llama render() después de generar\n"
                    comment += f"{indent}// No necesitamos continuar renderizando aquí (causa duplicación)\n"
                    return_line = f"{indent}return;\n"
                    lines.insert(i + 1, comment + return_line)
                    
                    content = "\n".join(lines)
                    file_path.write_text(content, encoding="utf-8")
                    print("✅ Fix B Fase 2 aplicado exitosamente (método alternativo)")
                    print(f"   - Insertado return en línea {i + 2}")
                break
    else:
        print("❌ No se encontró el patrón. Código actual:")
        for i, line in enumerate(content.split("\n")[48:56], start=49):
            print(f"{i}: {line}")
