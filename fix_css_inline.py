"""
fix_css_inline.py
Compacta los atributos style="..." multilínea en una sola línea
para que el browser no los interprete como texto plano.
Afecta solo strings dentro de st.markdown(f\"\"\"...\"\"\")
"""
import re
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

def compact_style_attr(match):
    """Recibe style="  \n   prop:val;\n   prop2:val2;\n" y lo compacta."""
    inner = match.group(1)
    # Junta las líneas, quita espacios extra
    compact = " ".join(line.strip() for line in inner.splitlines() if line.strip())
    return f'style="{compact}"'

# Patrón: style=" ... (multilínea, sin > ni " dentro hasta el cierre)
# Usa DOTALL para que . capture saltos de línea
pattern = re.compile(r'style="\s*\n((?:[^"<>]|\n)*?)"', re.DOTALL)

before = pattern.findall(text)
# Solo aplica si hay propiedades CSS reales (contiene :)
def should_compact(inner):
    return ":" in inner and "\n" in inner.strip()

count = 0
def replacer(m):
    global count
    inner = m.group(1)
    if should_compact(inner):
        compact = " ".join(line.strip() for line in inner.splitlines() if line.strip())
        count += 1
        return f'style="{compact}"'
    return m.group(0)

text2 = pattern.sub(replacer, text)
print(f"Atributos style compactados: {count}")

import ast
try:
    ast.parse(text2)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)

SRC.write_text(text2, encoding="utf-8")
print(f"Guardado: {SRC}")
