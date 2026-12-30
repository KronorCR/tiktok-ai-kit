from pathlib import Path

file_path = Path("frontend/js/pasos/paso3-desglose.js")
content = file_path.read_text(encoding="utf-8")

# Agregar log al inicio de render()
old_render = "  async render() {\n    this.container.innerHTML = '';"

new_render = """  async render() {
    // 🔍 DEBUG: Log para detectar llamadas duplicadas
    console.log('[Paso3-DEBUG] render() llamado', {
      timestamp: new Date().toISOString(),
      hasBreakdown: !!this.proyecto.breakdown,
      containerChildren: this.container.children.length,
      stackTrace: new Error().stack.slice(0, 500)
    });
    
    this.container.innerHTML = '';"""

if old_render in content:
    content = content.replace(old_render, new_render)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Debug logs agregados a render()")
else:
    print("❌ No se encontró el patrón en render()")

# Agregar log a _renderPersonajes()
old_personajes = "  _renderPersonajes() {\n    const section = document.createElement('div');"

new_personajes = """  _renderPersonajes() {
    // 🔍 DEBUG: Detectar llamadas duplicadas
    console.log('[Paso3-DEBUG] _renderPersonajes() llamado', {
      numPersonajes: this.breakdown.characters?.length,
      containerChildren: this.container.children.length
    });
    
    const section = document.createElement('div');"""

if old_personajes in content:
    content = content.replace(old_personajes, new_personajes)
    file_path.write_text(content, encoding="utf-8")
    print("✅ Debug logs agregados a _renderPersonajes()")
else:
    print("❌ No se encontró el patrón en _renderPersonajes()")

print("\\n✅ Fix B Fase 1: Debug logs agregados")
print("👉 Recarga la página y abre DevTools > Console")
print("   Busca: [Paso3-DEBUG]")
print("   Si aparece 2 veces → hay doble render")
