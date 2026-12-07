"""
restore_tildes.py
Repara todas las tildes perdidas como ? en app_v2.py.
Estrategia: diccionario de pares (roto, correcto) construido desde las
ocurrencias reales del archivo, revisando palabra a palabra.
"""
import re
from pathlib import Path
from collections import Counter

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

# Encuentra todos los tokens con ? entre letras
broken = re.findall(r'[a-zA-ZáéíóúñÁÉÍÓÚÑ]+\?[a-zA-ZáéíóúñÁÉÍÓÚÑ]*', text)
freq = Counter(broken)
print("Tokens rotos más frecuentes:")
for token, count in freq.most_common(50):
    print(f"  {count:4d}x  {token}")
