"""Audit camera_lock and style_prompt lengths in estilos_catalogo.json."""
import json

cat = json.load(open("data/estilos_catalogo.json", encoding="utf-8"))

# Flatten: cat is list of categoria objects, each with 'estilos' list
all_estilos = []
for categoria in cat:
    for e in categoria.get("estilos", []):
        all_estilos.append(e)

print(f"Total estilos: {len(all_estilos)}")
print(f"{'id':35s} {'camera_lock':30s} sp_len")
print("-" * 80)
for e in all_estilos:
    v = e.get("veo", {})
    sp = e.get("style_prompt", "")
    cam = v.get("camera_lock", "?")
    print(f"{e.get('id','?'):35s} {cam:30s} {len(sp):3d}")
