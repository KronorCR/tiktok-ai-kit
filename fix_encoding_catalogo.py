"""
Script para corregir encoding del catálogo de estilos
"""
import json

# Mapeo de secuencias UTF-8 mal interpretadas a caracteres correctos
FIXES = {
    'Ã©': 'é',
    'Ã³': 'ó',
    'Ã¡': 'á',
    'Ã­': 'í',
    'Ãº': 'ú',
    'Ã±': 'ñ',
    'Ã‰': 'É',
    'Ãš': 'Ú',
    'Ã¼': 'ü',
    'Ã¤': 'ä',
    'Ã¶': 'ö',
    'Ã³n': 'ón',
    'Ã¡fica': 'áfica',
    'Ã­cula': 'ícula',
}

# Leer el JSON actual
with open('data/estilos_catalogo.json', 'r', encoding='utf-8') as f:
    contenido = f.read()

# Aplicar correcciones
contenido_corregido = contenido
for malo, bueno in FIXES.items():
    contenido_corregido = contenido_corregido.replace(malo, bueno)

# Parsear y guardar
catalogo = json.loads(contenido_corregido)
with open('data/estilos_catalogo.json', 'w', encoding='utf-8') as f:
    json.dump(catalogo, f, ensure_ascii=False, indent=2)

print(f"✅ Catálogo corregido: {len(catalogo)} categorías")

# Verificar
texto_final = json.dumps(catalogo, ensure_ascii=False)
if 'Película' in texto_final and 'dramática' in texto_final:
    print("✅ Caracteres con tilde corregidos correctamente")
    print(f"   Encontrados: {texto_final.count('í')} í, {texto_final.count('á')} á, {texto_final.count('ó')} ó")
else:
    print("⚠️ Aún hay problemas con tildes")
