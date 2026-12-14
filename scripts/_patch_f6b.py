"""Trim animales_marinos and fruta_humana style_prompt to <= 350 chars."""
import json

CATALOG_PATH = "data/estilos_catalogo.json"

FIXES = {
    "animales_marinos": (
        "Vibrant underwater CGI world. Anthropomorphic marine animals with expressive faces, "
        "smooth rounded bodies and saturated colors. Soft caustic lighting through clear tropical water. "
        "Coral reef sets with pastel pinks, teals and yellows. Clean outlines, Pixar-quality shading. "
        "Stylized glossy skin and fin textures. No photorealism, no dark water."
    ),
    "fruta_humana": (
        "Cel-shaded anthropomorphic fruits with bold outlines, exaggerated proportions and bright colors. "
        "Characters have fruit-colored skin textures -- orange peel, apple shine, grape translucency. "
        "Flat shading with hard shadows, Saturday-morning-cartoon feel. "
        "Cheerful tropical backgrounds. No photorealism, no soft subsurface scattering."
    ),
    "piedra_preciosa": (
        "Anthropomorphic gemstone characters with faceted crystalline skin, translucent depth and prismatic light effects. "
        "Rich jewel-tone palette: emerald greens, sapphire blues, ruby reds. "
        "Smooth 3D surfaces with sharp specular highlights and internal light scatter. "
        "Dark velvety backgrounds to emphasize gem glow. No organic textures, no dirt."
    ),
    "bubble_tea": (
        "Kawaii 3D characters styled as bubble tea drinks: soft pastel bodies, boba pearl accessories, "
        "straw-shaped limbs and transparent cup-like forms. "
        "Warm diffuse lighting, gentle rim light, clean white backgrounds. "
        "Rounded shapes, no hard edges. Sweet and cheerful atmosphere, no dark tones."
    ),
}

cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
changed = []
for categoria in cat:
    for e in categoria.get("estilos", []):
        eid = e.get("id", "")
        if eid in FIXES:
            new_sp = FIXES[eid]
            old_len = len(e.get("style_prompt") or "")
            e["style_prompt"] = new_sp
            changed.append((eid, old_len, len(new_sp)))

json.dump(cat, open(CATALOG_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for eid, old, new in changed:
    print(f"{eid}: {old} -> {new} chars")
