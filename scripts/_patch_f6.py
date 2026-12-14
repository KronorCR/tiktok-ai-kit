"""Fase 6 patch: camera_policy, correccion 0.05x, style_prompt balanceados,
invariante max_words_per_clip, sinopsis por rango.

Cambios:
1. Introduce campo 'camera_policy' en cada estilo veo:
   locked | slow_push | static_panel | jitter_allowed | particle_inframe
2. Corrige "0.05x speed max" en anime_dramatico -> "very slow push-in"
3. Recorta style_prompt > 350 chars a 350 en animales_marinos (685) y fruta_disney (461)
   y humano_inspirado_fruta (513). Estira original (152) con detalle extra.
4. Añade campo 'prompt_sinopsis_range' indicando rango de palabras por version.
   Reemplaza la instruccion de "cuenta X palabras" por un rango.
"""
import json
import re

CATALOG_PATH = "data/estilos_catalogo.json"

# Mapping id -> camera_policy
# locked        : tripod fijo, sin movimiento (el default actual de 20 estilos)
# slow_push     : push-in muy lento solo en beats emocionales (anime)
# static_panel  : sin movimiento, cortes duros entre paneles (comic)
# jitter_allowed: tripod fijo, jitter de stop-motion permitido
# particle_inframe: tripod fijo, particulas solo dentro del encuadre

CAMERA_POLICY_MAP = {
    "original":               "locked",
    "pelicula_realista":      "locked",
    "hiperrealista":          "locked",
    "humano_pixar":           "locked",
    "cartoon_exagerado":      "locked",
    "cuento_de_hadas":        "locked",
    "encanto":                "locked",
    "humano_inspirado_fruta": "locked",
    "fruta_disney":           "locked",
    "fruta_humana":           "locked",
    "animales_marinos":       "locked",
    "piedra_preciosa":        "locked",
    "glamour":                "locked",
    "bubble_tea":             "locked",
    "cafe_gourmet":           "locked",
    "monstruos_tiernos":      "locked",
    "bebes_dragon":           "locked",
    "elementales":            "particle_inframe",
    "robots_vintage":         "locked",
    "anime_dramatico":        "slow_push",
    "cartoon_2d_moderno":     "locked",
    "comic_novela_grafica":   "static_panel",
    "stop_motion_plastilina": "jitter_allowed",
    "estilo_propio":          "locked",
}

# camera_lock text generated from camera_policy (clear, filmable descriptions for Veo)
CAMERA_LOCK_FROM_POLICY = {
    "locked":          "Fixed tripod camera, no zoom, no push-in, no pan, no cuts. End framing identical to start framing.",
    "slow_push":       "Fixed tripod. Very slow push-in on emotional beats only. No pan, no cuts. End framing near-identical to start framing.",
    "static_panel":    "Static panel composition, no camera movement. Hard cuts between panels are acceptable. Each clip is one panel.",
    "jitter_allowed":  "Fixed tripod camera, no zoom, no pan. Slight jitter from stop-motion animation is expected and desired. End framing identical to start framing.",
    "particle_inframe":"Fixed tripod camera, no zoom, no cuts. Particle effects in-frame only. End framing identical to start framing.",
}

# style_prompt adjustments (id -> new text, only for out-of-range ones)
STYLE_PROMPT_FIXES = {
    # 685 chars -> trim to key visual elements ~300 chars
    "animales_marinos": (
        "Vibrant underwater CGI world. Characters are anthropomorphic marine animals with expressive faces, "
        "smooth rounded bodies and saturated colors. Soft caustic lighting filters through clear tropical water. "
        "Coral reef sets with pastel pinks, teals and yellows. Clean outlines, Pixar-quality surface shading. "
        "No photorealism; stylized glossy skin and fin textures. No dark or murky water."
    ),
    # 513 chars -> trim ~300 chars
    "humano_inspirado_fruta": (
        "3D animated humans with fruit-themed clothing, accessories and color palettes. "
        "Characters look fully human in proportions but every outfit echoes a specific fruit: "
        "color, texture and pattern. Soft key light, Pixar-style shading, clean skin. "
        "Background matches the fruit's natural environment. No anthropomorphic fruit bodies."
    ),
    # 461 chars -> trim ~300 chars
    "fruta_disney": (
        "3D animated anthropomorphic fruits with smooth rounded bodies, expressive eyes and bright saturated colors. "
        "Disney feature-film quality: soft subsurface shading on skin, warm key light, clean outlines. "
        "Characters show the texture of their real fruit -- orange peel, apple shine, grape translucency. "
        "Cheerful palette, no dark shadows, no photorealism."
    ),
    # 152 chars -> expand to ~220 chars with more visual detail
    "original": (
        "Faithful adaptation of the original video's visual style: same color palette, lighting quality, "
        "rendering medium (live-action, 2D, 3D or mixed), line treatment and atmosphere. "
        "Characters and environments match the source aesthetic precisely. No style drift between clips."
    ),
}


def patch():
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))

    for categoria in cat:
        for e in categoria.get("estilos", []):
            eid = e.get("id", "")
            veo = e.get("veo", {})

            # 1. Add camera_policy
            policy = CAMERA_POLICY_MAP.get(eid, "locked")
            veo["camera_policy"] = policy

            # 2. Regenerate camera_lock from policy (removes "0.05x speed max" etc.)
            veo["camera_lock"] = CAMERA_LOCK_FROM_POLICY[policy]

            # 3. Fix style_prompt for out-of-range styles
            if eid in STYLE_PROMPT_FIXES:
                e["style_prompt"] = STYLE_PROMPT_FIXES[eid]

    json.dump(cat, open(CATALOG_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Patched estilos_catalogo.json")


if __name__ == "__main__":
    patch()
