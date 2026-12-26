"""
Corregir encoding UTF-8 triple en estilos_catalogo.json
"""
import json
from pathlib import Path

# Leer archivo actual
catalog_path = Path('data/estilos_catalogo.json')

# Leer el archivo en diferentes encodings para detectar el problema
with open(catalog_path, 'rb') as f:
    bytes_contenido = f.read()

# Intentar decodificar UTF-8 -> Latin-1 -> UTF-8 (triple encoding)
try:
    # Paso 1: Leer como UTF-8 (lo que tenemos)
    texto_utf8 = bytes_contenido.decode('utf-8')
    
    # Paso 2: Encode a Latin-1 (revertir la interpretación incorrecta)
    bytes_latin1 = texto_utf8.encode('latin-1')
    
    # Paso 3: Decode correctamente como UTF-8
    texto_correcto = bytes_latin1.decode('utf-8')
    
    # Intentar parsear el JSON
    catalogo = json.loads(texto_correcto)
    
    print(f"✅ Decodificación exitosa con método triple-encoding")
    
except Exception as e:
    print(f"❌ Método triple-encoding falló: {e}")
    print("Intentando método de mapeo directo...")
    
    # Plan B: Mapeo directo de secuencias conocidas
    with open(catalog_path, 'r', encoding='utf-8') as f:
        texto = f.read()
    
    # Mapeo exhaustivo de secuencias comunes
    mapeo = {
        'Ã©': 'é',
        'Ã³': 'ó',
        'Ã¡': 'á',
        'Ã­': 'í',
        'Ãº': 'ú',
        'Ã±': 'ñ',
        'Ã‰': 'É',
        'Ãš': 'Ú',
        'Ã"': 'Ó',
        # Triple encoding específico
        'ÃƒÂ©': 'é',
        'ÃƒÂ³': 'ó',
        'ÃƒÂ¡': 'á',
        'ÃƒÂ­': 'í',
        'ÃƒÂº': 'ú',
        'ÃƒÂ±': 'ñ',
        # Palabras completas problemáticas
        'PelÃƒÂ­cula': 'Película',
        'EstÃƒÂ©tica': 'Estética',
        'cinematogrÃƒÂ¡fica': 'cinematográfica',
        'iluminaciÃƒÂ³n': 'iluminación',
        'dramÃƒÂ¡tica': 'dramática',
    }
    
    texto_correcto = texto
    for malo, bueno in mapeo.items():
        count = texto_correcto.count(malo)
        if count > 0:
            texto_correcto = texto_correcto.replace(malo, bueno)
            print(f"  Reemplazado '{malo}' → '{bueno}': {count} veces")
    
    catalogo = json.loads(texto_correcto)
    print(f"✅ Decodificación exitosa con mapeo directo")

# Guardar archivo corregido
with open(catalog_path, 'w', encoding='utf-8') as f:
    json.dump(catalogo, f, ensure_ascii=False, indent=2)

print(f"\n✅ Catálogo guardado: {len(catalogo)} categorías")

# Verificar caracteres clave
with open(catalog_path, 'r', encoding='utf-8') as f:
    texto_final = f.read()

checks = {
    'Película': '✅' if 'Película' in texto_final else '❌',
    'Estética': '✅' if 'Estética' in texto_final else '❌',
    'cinematográfica': '✅' if 'cinematográfica' in texto_final else '❌',
    'iluminación': '✅' if 'iluminación' in texto_final else '❌',
    'dramática': '✅' if 'dramática' in texto_final else '❌',
}

print("\n=== VERIFICACIÓN ===")
for palabra, estado in checks.items():
    print(f"{estado} '{palabra}'")

# Verificar que no quedan secuencias mal codificadas
malos = ['Ã©', 'Ã³', 'Ã¡', 'Ã­', 'ÃƒÂ', 'Ã±']
encontrados = [m for m in malos if m in texto_final]
if encontrados:
    print(f"\n⚠️ Aún hay secuencias problemáticas: {encontrados}")
else:
    print(f"\n✅ No se encontraron secuencias mal codificadas")
