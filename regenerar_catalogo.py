"""
Regenerar catálogo de estilos desde constants.py
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, 'src')

# Importar directamente la función que genera el catálogo
from ui.pasos_inicio import _render_paso_1_estilo
from constants import ESTILOS_CATALOGO_PATH

# Leer directamente del archivo que usa Streamlit
import json

catalog_path = Path(ESTILOS_CATALOGO_PATH)
if not catalog_path.exists():
    print(f"❌ No existe: {catalog_path}")
    sys.exit(1)

with open(catalog_path, 'r', encoding='utf-8') as f:
    # Leer como texto para poder hacer búsqueda y reemplazo
    texto_original = f.read()

print(f"Archivo leído: {len(texto_original)} bytes")
print(f"Muestra: {texto_original[:200]}")

# Mapeo de correcciones (doble encoding UTF-8)
correcciones = {
    'Ã©': 'é',
    'Ã³': 'ó',
    'Ã¡': 'á',
    'Ã­': 'í',
    'Ãº': 'ú',
    'Ã±': 'ñ',
    'Ã�': 'ÃƒÂ': 'í',  # Película -> PelÃƒÂcula
}

texto_corregido = texto_original
for malo, bueno in correcciones.items():
    antes = texto_corregido.count(malo)
    texto_corregido = texto_corregido.replace(malo, bueno)
    despues = texto_corregido.count(bueno)
    if antes > 0:
        print(f"  Reemplazado '{malo}' → '{bueno}': {antes} ocurrencias")

try:
    catalogo = json.loads(texto_corregido)
    
    # Guardar con encoding UTF-8 correcto
    output_path = Path('data') / 'estilos_catalogo.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Catálogo regenerado: {len(catalogo)} categorías")
    
    # Verificar
    with open(output_path, 'r', encoding='utf-8') as f:
        texto = f.read()
    
    if 'Película' in texto:
        print("✅ 'Película' correctamente guardado")
    if 'dramática' in texto:
        print("✅ 'dramática' correctamente guardado")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
