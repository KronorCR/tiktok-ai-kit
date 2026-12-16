import json, pathlib
cat = json.loads(pathlib.Path("data/estilos_catalogo.json").read_text(encoding="utf-8"))
estilos = cat if isinstance(cat, list) else cat.get("estilos", [])
print(f"{'ID':<30} {'t_s':>4} {'wps':>5}  camera_lock")
print("-" * 72)
for e in estilos:
    v = e.get("veo", {})
    t = v.get("timing_seconds", 8)
    w = v.get("words_per_second", 2.75)
    cl = str(v.get("camera_lock", ""))[:35]
    print(f"{e['id']:<30} {t:>4} {w:>5}  {cl}")
