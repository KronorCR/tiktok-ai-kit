"""Auditoría rápida de campos veo contaminados con texto de gemas."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "data" / "estilos_catalogo.json").read_text(encoding="utf-8"))
estilos = [e for cat in data for e in (cat.get("estilos") or [])]

GEM_MARKER = "faceted gemstone"

print("--- Estilos con texto de gemas en campos veo (excepto piedra_preciosa) ---")
for e in estilos:
    if e["id"] == "piedra_preciosa":
        continue
    v = e.get("veo") or {}
    campos = [k for k, val in v.items() if isinstance(val, str) and GEM_MARKER in val]
    if campos:
        print(f"  {e['id']} ({e.get('tipo_personaje')}): {campos}")

print()
print("--- leak_terms con 'gemstone' en estilos no-gema ---")
for e in estilos:
    if e["id"] == "piedra_preciosa":
        continue
    leak = e.get("leak_terms") or []
    if "gemstone" in leak:
        print(f"  {e['id']}: {leak}")

print()
print("--- Resumen de tipos de personaje en cabeza_de_objeto ---")
for e in estilos:
    if e.get("tipo_personaje") == "cabeza_de_objeto":
        v = e.get("veo") or {}
        print(f"  {e['id']}: identity_lock_default[:70] = {v.get('identity_lock_default','')[:70]}")
