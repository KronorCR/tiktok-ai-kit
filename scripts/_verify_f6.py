"""Verify Fase 6 invariants on estilos_catalogo.json."""
import json

cat = json.load(open("data/estilos_catalogo.json", encoding="utf-8"))
errors = []

for categoria in cat:
    for e in categoria.get("estilos", []):
        eid = e.get("id", "?")
        veo = e.get("veo", {})
        sp = e.get("style_prompt")

        # 1. camera_policy present
        if "camera_policy" not in veo:
            errors.append(f"{eid}: missing camera_policy")

        # 2. camera_lock not empty
        if not veo.get("camera_lock"):
            errors.append(f"{eid}: empty camera_lock")

        # 3. anime: no "0.05x" in camera_lock
        if eid == "anime_dramatico" and "0.05x" in (veo.get("camera_lock") or ""):
            errors.append(f"{eid}: camera_lock still has '0.05x'")

        # 4. style_prompt length 150-350 (skip None = estilo_propio)
        if sp is not None:
            if len(sp) < 150:
                errors.append(f"{eid}: style_prompt too short ({len(sp)} chars)")
            elif len(sp) > 350:
                errors.append(f"{eid}: style_prompt too long ({len(sp)} chars)")

        # 5. max_words_per_clip invariant
        timing = veo.get("timing_seconds", 8)
        wps = veo.get("words_per_second", 2.75)
        mwc = veo.get("max_words_per_clip")
        if mwc is not None:
            import math
            expected = math.floor(timing * wps)
            if mwc != expected:
                errors.append(f"{eid}: max_words_per_clip={mwc} != floor({timing}*{wps})={expected}")

if errors:
    print("ERRORS:")
    for e in errors:
        print(f"  {e}")
else:
    print("All invariants OK")
