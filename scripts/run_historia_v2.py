"""
Run mínimo: llama a build_historia_request v2 con la ficha real guardada
y muestra las 3 versiones resultantes.
"""
import sys, json, time
sys.path.insert(0, r"C:\ProyectoTikTok\src")

from llm import orchestrator as orch
from llm.steps import build_historia_request

SESSION_FILE = r"C:\ProyectoTikTok\data\sessions\de0e5752c8f0.json"

with open(SESSION_FILE, encoding="utf-8") as f:
    sesion = json.load(f)

ficha  = sesion["ficha_maestra"]
estilo = {
    "nombre": "Animales marinos",
    "style_prompt": (
        "Premium 3D animated feature-film look. Fully anthropomorphic marine animal: "
        "an upright adult sea animal with its own animal head, skin and anatomy, standing and dressed like a person, "
        "with human-like posture and hands (claws for crustaceans). Stylized-realistic proportions, large expressive "
        "eyes on the front of the face, thick expressive eyebrows, heavy eyelids, a strong personality readable in "
        "the face. Rich micro-texture on skin, scales or shell, subtle subsurface scattering, realistic fabric detail "
        "on the clothes (stitching, folds, zippers, metal buttons). Soft warm studio lighting with a gentle rim light, "
        "rich saturated colors, polished smooth render, playful comedic mood."
    ),
    "negative_rules": (
        "No human head, no land animals, no realistic animal photography, no horror or scary sea-monster look, "
        "no translucent or glowing skin, no flat 2D look, no extra characters, no background props. Adult body only."
    ),
    "tipo_personaje": "antropomorfico",
}
modo = "remake"

req = build_historia_request(ficha, estilo, [], modo)

print("=" * 60)
print("SISTEMA (primeros 500 chars):")
print(req.system[:500])
print("\nUSUARIO:")
print(req.prompt)
print("=" * 60)

import time
t0 = time.time()
resp = orch.call("historia", req, ficha=ficha)
elapsed = time.time() - t0
print(f"\nProveedor usado: {resp.provider}  |  {elapsed:.1f}s")

data = resp.parsed_json or {}
if not data:
    print("ERROR: respuesta vacía —", resp.raw_text[:300])
    sys.exit(1)

for key in ["version_1", "version_2", "version_3"]:
    v = data.get(key, {})
    nwords = len((v.get("sinopsis") or "").split())
    print(f"\n{'='*55}")
    print(f"  {key.upper()} — {v.get('titulo','')}")
    print(f"  Ángulo     : {v.get('angulo','')}")
    print(f"  Qué cambia : {v.get('que_cambia','')}")
    print(f"  Sirve tesis: {v.get('como_sirve_a_la_tesis','')}")
    print(f"  Ambientación: {v.get('ambientacion','')}")
    print(f"  Hook [{v.get('hook_categoria','')}]: {v.get('hook_apertura','')}")
    print(f"  Sinopsis ({nwords} palabras):")
    print(f"    {v.get('sinopsis','')}")
    print(f"  Gancho final: {v.get('gancho_final','')}")
    pers = v.get("personajes") or []
    print(f"  Personajes ({len(pers)}):")
    for p in pers:
        print(f"    {p.get('id')} {p.get('nombre')} [{p.get('especie','-')}] — {p.get('rasgo_visual','')}")
