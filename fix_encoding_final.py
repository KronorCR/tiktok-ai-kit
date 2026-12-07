"""
fix_encoding_final.py
Repara double/triple encoding UTF-8 en app_v2.py.

Todos los caracteres corruptos provienen de leer el archivo como latin-1
y reescribirlo como UTF-8 (una o dos veces). El ciclo correcto es:
  texto_roto.encode('latin-1', errors='replace').decode('utf-8', errors='replace')

Se itera hasta que ya no haya cambios (máximo 3 ciclos = cubre triple encoding).
Se trabaja sobre bytes brutos para no perder información.
"""
import re
import shutil
from pathlib import Path

SRC = Path("src/app_v2.py")
BAK = Path("src/app_v2.py.bak_before_final_fix")

# -- backup --
shutil.copy2(SRC, BAK)
print(f"Backup: {BAK}")

raw = SRC.read_bytes()

# Detecta y quita BOM si existe
if raw.startswith(b'\xef\xbb\xbf'):
    raw = raw[3:]
    print("BOM eliminado")

# Decodifica como UTF-8 (el archivo está en UTF-8 ahora)
text = raw.decode('utf-8', errors='replace')

def fix_once(s: str) -> str:
    """Un ciclo de reparación: trata cada carácter como si fuera cp1252 mal decodificado.
    cp1252 (Windows-1252) cubre 0x80-0x9F que latin-1 puro rechaza, y es el origen
    real del doble encoding en Windows."""
    try:
        return s.encode('cp1252', errors='replace').decode('utf-8', errors='replace')
    except Exception:
        return s

# Aplica hasta que converja (máximo 3 veces)
prev = ""
for cycle in range(1, 4):
    fixed = fix_once(text)
    if fixed == text:
        print(f"Convergido en ciclo {cycle - 1}")
        break
    # Cuenta cuántos caracteres cambiaron
    changed = sum(1 for a, b in zip(text, fixed) if a != b)
    print(f"Ciclo {cycle}: {changed} caracteres reparados")
    prev = text
    text = fixed

# Verifica: no deben quedar secuencias rotas conocidas
bad_patterns = [
    rb'\xc3\xa9',   # é doble-encoded
    rb'\xc3\xb3',   # ó doble-encoded
    rb'\xc3\xa1',   # á doble-encoded
    rb'\xc3\xad',   # í doble-encoded
    rb'\xc3\xba',   # ú doble-encoded
    rb'\xc3\xb1',   # ñ doble-encoded
    rb'\xc3\x93',   # Ó doble-encoded
    rb'\xc3\x81',   # Á doble-encoded
]
result_bytes = text.encode('utf-8')
remaining = {p: result_bytes.count(p) for p in bad_patterns if result_bytes.count(p) > 0}
if remaining:
    print(f"ADVERTENCIA: quedan secuencias doble-encoded: {remaining}")
else:
    print("Verificación OK: no quedan secuencias doble-encoded conocidas")

# Verifica sintaxis Python
import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR de sintaxis: {e}")
    print("Revirtiendo...")
    shutil.copy2(BAK, SRC)
    raise SystemExit(1)

# Escribe el archivo reparado
SRC.write_text(text, encoding='utf-8')
print(f"Escrito: {SRC}  ({len(text.splitlines())} líneas)")

# Reporte final de caracteres problemáticos restantes
remaining_visual = []
for i, line in enumerate(text.splitlines(), 1):
    if re.search(r'[ÃÂ\ufffd]', line) or re.search(r'ð[ÅÂ]', line):
        remaining_visual.append((i, line.strip()[:80]))

if remaining_visual:
    print(f"\nQuedan {len(remaining_visual)} líneas con posible corrupción visual:")
    for ln, content in remaining_visual[:10]:
        print(f"  L{ln}: {content}")
else:
    print("\nTodas las líneas verificadas: encoding limpio ✓")
