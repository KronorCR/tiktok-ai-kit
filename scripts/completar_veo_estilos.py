"""completar_veo_estilos.py -- Rellena el bloque veo/casting/leaks de cada estilo.

Fase 2 del plan de calidad. Es determinista: sin LLM. Lee data/tipos_personaje.json
y escribe en data/estilos_catalogo.json los campos nuevos de cada estilo:

  - veo{...}        texts Veo del tipo de personaje (identity lock, keep, cámara...)
  - casting_rule    cómo castear un personaje en el mundo del estilo
  - leak_terms       términos de otros estilos prohibidos en la salida generada
  - prompt_version   1 (punto de partida de la Fase 7)

Los dos estilos de referencia (animales_marinos, piedra_preciosa) reciben el
bloque veo EXACTO de los respaldos actuales de historia.py, para que sus
salidas Veo no cambien ni un carácter.

Uso:  python scripts/completar_veo_estilos.py
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "data" / "estilos_catalogo.json"
TIPOS = RAIZ / "data" / "tipos_personaje.json"

CAMARA_FIJA = (
    "Fixed tripod camera, no zoom, no push-in, no pan, no cuts. "
    "End framing identical to start framing."
)

# Bloque veo idéntico a los respaldos de gemas de historia.py: los estilos de
# referencia siguen produciendo exactamente la misma salida Veo que hoy.
VEO_REFERENCIA = {
    "timing_seconds": 8,
    "words_per_second": 2.75,
    "max_words_per_clip": 23,
    "camera_lock": CAMARA_FIJA,
    "performance_note": (
        "Broad cartoon-style expressions. No subtle looks — everything readable "
        "from two meters. All characters act continuously until last frame."
    ),
    "identity_lock_default": (
        "Every surface that is not clothing is faceted gemstone. Eyes are large "
        "glossy orbs etched into the gem facet — no separate eyebrows, no "
        "eyelashes outside the crystal surface."
    ),
    "identity_template": "Every surface that is not clothing is faceted gemstone crystal.",
    "keep_base": (
        "Smooth glossy gem surfaces on every head, neck, shoulder, arm and hand. "
        "Intact unbroken gems. Well-formed hands with five fingers each. "
        "No flesh-colored skin anywhere. No text or watermark."
    ),
    "keep_extra_template": "{nombre}'s {head_mat} surface catching light at all times.",
    "reinforce_note": "Reinforce gem material on arms and hands in the second half of the clip.",
    "fps_generacion": 24,
}

ESTILOS_REFERENCIA = ("piedra_preciosa",)


# Overrides específicos por estilo que no se pueden inferir del tipo genérico.
# Cada entrada sobreescribe SOLO los campos listados, sin tocar el resto del bloque veo.
VEO_OVERRIDES: dict[str, dict] = {
    # ---- robots_vintage: chrome es parte del estilo, no un término prohibido ----
    "robots_vintage": {
        "identity_lock_default": (
            "The character is a chrome vintage robot: same chassis shape, riveted "
            "panels, glowing LED eyes and antenna in every clip."
        ),
        "identity_template": (
            "The character is a chrome vintage robot with a consistent chassis and panel layout."
        ),
        "keep_base": (
            "Visible mechanical joints, rivets and chrome metal finish. "
            "No organic skin or human face. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same chrome chassis finish and panel layout across all clips.",
        "reinforce_note": "Reinforce chrome finish, rivets and joint visibility in the second half of the clip.",
        "casting_rule": (
            "Robot retro cromado con cuerpo de metal remachado, ojos LED y pantalla como cara; "
            "articulaciones y paneles fijos, sin piel orgánica."
        ),
        # leak_terms: se calcula automáticamente por tipo (no se hardcodea aquí)
        # chrome NO debe estar en los prohibidos porque es parte del estilo
    },
    # ---- humano_estilizado específicos ----
    "glamour": {
        "identity_lock_default": (
            "Same tall slender fashion character in every clip: same elongated proportions, "
            "couture outfit, glossy skin tone and hairstyle."
        ),
        "identity_template": (
            "Same tall fashion character with consistent elongated silhouette and couture outfit."
        ),
        "keep_base": (
            "Consistent elongated proportions, couture fabrics and glossy skin. "
            "No cartoon proportions. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same elongated silhouette and couture outfit across all clips.",
        "reinforce_note": "Reinforce elongated proportions and couture detail in the second half of the clip.",
        "casting_rule": (
            "Humano estilizado de proporciones altas y esbeltas con vestuario de alta costura; "
            "repite silueta, tono de piel y look en cada escena."
        ),
    },
    "encanto": {
        "identity_lock_default": (
            "Same expressive 3D character in every clip: same warm brown skin tone, "
            "embroidered outfit and hair silhouette with floral or textile accents."
        ),
        "identity_template": (
            "Same expressive 3D character with consistent warm skin tone and embroidered outfit."
        ),
        "keep_base": (
            "Consistent warm skin tone, embroidered textile detail and outfit. "
            "No realistic skin pores. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same embroidered outfit and warm skin tone across all clips.",
        "reinforce_note": "Reinforce embroidered detail and warm skin tone in the second half of the clip.",
        "casting_rule": (
            "Humano animado 3D con tono de piel cálido y vestuario cotidiano con detalles "
            "bordados latinoamericanos; exagera expresiones dentro del look vibrante del estilo."
        ),
    },

    # ---- criaturas específicas ----
    "monstruos_tiernos": {
        "identity_lock_default": (
            "The character is a small friendly monster: same rounded body shape, "
            "colorful fur or scale pattern and big friendly eyes in every clip."
        ),
        "identity_template": (
            "Same friendly monster with a consistent rounded body, fur color and eye shape."
        ),
        "keep_base": (
            "Consistent fur or scale color and pattern, same rounded body and eye size. "
            "No horror anatomy. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same fur color and rounded body shape across all clips.",
        "reinforce_note": "Reinforce fur color, pattern and rounded anatomy in the second half of the clip.",
        "casting_rule": (
            "Criatura monstruosa tierna con cuerpo redondeado, pelaje o escamas de color vivo "
            "y ojos grandes amigables; proporciones de mascota, sin look de terror."
        ),
    },
    "bebes_dragon": {
        "identity_lock_default": (
            "The character is a baby dragon: same chubby rounded body, iridescent scale color, "
            "tiny wings and oversized eyes in every clip."
        ),
        "identity_template": (
            "Same baby dragon with consistent iridescent scales, tiny wings and chubby proportions."
        ),
        "keep_base": (
            "Consistent iridescent scale color, same tiny wing shape and chubby proportions. "
            "No adult dragon anatomy. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same iridescent scale color and tiny wings across all clips.",
        "reinforce_note": "Reinforce iridescent scale color and wing shape in the second half of the clip.",
        "casting_rule": (
            "Bebé dragón con escamas iridiscentes, alas pequeñas y ojos grandes; "
            "proporciones rechonchas de bebé, sin dientes aterradores ni fuego violento."
        ),
    },

    # ---- humano_ilustrado específicos ----
    "cuento_de_hadas": {
        "identity_lock_default": (
            "Same fairy-tale illustrated character in every clip: same ink outline style, "
            "pastel and jewel-tone palette, ornate period outfit and hairstyle."
        ),
        "identity_template": (
            "Same fairy-tale character with consistent ink outlines and pastel jewel-tone palette."
        ),
        "keep_base": (
            "Consistent ink outline weight, pastel watercolor shading and ornate outfit detail. "
            "No photoreal textures. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same ink outline and jewel-tone palette across all clips.",
        "reinforce_note": "Reinforce ink outline weight and pastel palette in the second half of the clip.",
        "casting_rule": (
            "Humano ilustrado con línea de tinta fina y acabado acuarela de cuento europeo; "
            "mantiene paleta de 3 colores pastel + joya y vestuario de época en cada escena."
        ),
    },
    "anime_dramatico": {
        "identity_lock_default": (
            "Same anime character in every clip: same large glossy eyes with detailed highlights, "
            "cel-shaded hair shape and outfit color palette."
        ),
        "identity_template": (
            "Same anime character with consistent glossy eyes, cel-shaded hair and outfit palette."
        ),
        "keep_base": (
            "Consistent cel-shaded coloring, same hair silhouette and outfit. "
            "No 3D render look. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same cel-shaded hair shape and outfit palette across all clips.",
        "reinforce_note": "Reinforce cel-shaded hair silhouette and eye highlights in the second half of the clip.",
        "casting_rule": (
            "Humano de anime con línea limpia, ojos grandes con destellos y sombreado de celdas; "
            "mantiene diseño de personaje adulto único y paleta cerrada en cada escena."
        ),
    },
    "comic_novela_grafica": {
        "identity_lock_default": (
            "Same graphic novel character in every clip: same bold ink outlines, "
            "flat color fills with halftone shadows and consistent outfit."
        ),
        "identity_template": (
            "Same graphic novel character with consistent bold ink outlines and flat color fills."
        ),
        "keep_base": (
            "Consistent bold ink outlines, flat color palette and halftone shadow style. "
            "No painterly or photographic textures. No text or watermark."
        ),
        "keep_extra_template": "{nombre} keeps the same bold ink style and color fills across all clips.",
        "reinforce_note": "Reinforce bold ink outlines and flat color fills in the second half of the clip.",
        "casting_rule": (
            "Humano de novela gráfica con línea gruesa bold, rellenos planos y sombras en trama; "
            "mantiene diseño de personaje adulto único y paleta editorial en cada escena."
        ),
    },

    # ---- bubble_tea y cafe_gourmet (ya corregidos en la iteración anterior) ----
    "bubble_tea": {
        "identity_lock_default": (
            "The head is a transparent bubble tea cup with tapioca pearls visible inside "
            "and a straw on top; face on the front of the cup, same cup shape and straw "
            "color in every clip."
        ),
        "identity_template": (
            "The head is a transparent bubble tea cup; same cup shape and pearl fill in every clip."
        ),
        "keep_base": (
            "Consistent translucent cup material, same tapioca pearl fill, same straw color. "
            "No text or logos on the cup. No human skin on head or neck. No text or watermark."
        ),
        "keep_extra_template": "{nombre}'s bubble tea cup stays transparent with visible pearls across all clips.",
        "reinforce_note": "Reinforce the translucent cup shape and pearl fill in the second half of the clip.",
        "casting_rule": (
            "Adulto vestido cuya cabeza es un vaso de bubble tea transparente con tapioca y popote; "
            "cara en la parte frontal del vaso, sin rasgos humanos fuera del vaso."
        ),
    },
    "cafe_gourmet": {
        "identity_lock_default": (
            "The head is a ceramic coffee cup with latte art on top and an espresso-brown body; "
            "face on the front of the cup, same cup shape and latte art style in every clip."
        ),
        "identity_template": (
            "The head is a coffee cup; same cup shape, ceramic color and latte art in every clip."
        ),
        "keep_base": (
            "Consistent ceramic cup material, same espresso-brown color and latte art on top. "
            "No text or logos on the cup. No human skin on head or neck. No text or watermark."
        ),
        "keep_extra_template": "{nombre}'s coffee cup keeps the same ceramic finish and latte art across all clips.",
        "reinforce_note": "Reinforce the ceramic cup shape and latte art in the second half of the clip.",
        "casting_rule": (
            "Adulto vestido cuya cabeza es una taza de café artesanal con latte art visible; "
            "cara en la parte frontal de la taza, sin rasgos humanos fuera de la taza."
        ),
    },
}


def _leak_terms(tipo_actual: str, tipos: dict) -> list[str]:
    """Términos distintivos de los DEMÁS tipos: no deben aparecer en este estilo."""
    propios = set(tipos[tipo_actual].get("leak_terms", []))
    ajenos: set[str] = set()
    for otro, datos in tipos.items():
        if otro == tipo_actual:
            continue
        ajenos.update(datos.get("leak_terms", []))
    return sorted(ajenos - propios)


def main() -> int:
    tipos = json.loads(TIPOS.read_text(encoding="utf-8"))
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))

    faltan_tipos: set[str] = set()
    tocados = 0
    for categoria in catalogo:
        for estilo in categoria.get("estilos") or []:
            tipo = str(estilo.get("tipo_personaje") or "")
            if tipo not in tipos:
                faltan_tipos.add(tipo)
                continue
            base = tipos[tipo]
            if estilo.get("id") in ESTILOS_REFERENCIA:
                estilo["veo"] = dict(VEO_REFERENCIA)
            else:
                estilo["veo"] = {
                    "timing_seconds": 8,
                    "words_per_second": 2.75,
                    "max_words_per_clip": 23,
                    "camera_lock": CAMARA_FIJA,
                    "performance_note": base["performance_note"],
                    "identity_lock_default": base["identity_lock_default"],
                    "identity_template": base["identity_template"],
                    "keep_base": base["keep_base"],
                    "keep_extra_template": base["keep_extra_template"],
                    "reinforce_note": base["reinforce_note"],
                    "fps_generacion": 24,
                }
            # Aplicar overrides específicos por estilo si existen (sobreescriben el tipo genérico)
            override = VEO_OVERRIDES.get(str(estilo.get("id", "")))
            if override:
                for campo, valor in override.items():
                    if campo in ("casting_rule", "leak_terms"):
                        estilo[campo] = valor
                    else:
                        estilo["veo"][campo] = valor

            # Defaults del tipo si aún no se llenaron por override
            estilo.setdefault("casting_rule", base["casting_rule"])
            # leak_terms siempre se recalcula para garantizar coherencia
            if "leak_terms" not in (override or {}):
                computed = _leak_terms(tipo, tipos)
                # robots_vintage usa chrome en su style_prompt: quitarlo de prohibidos
                if estilo.get("id") == "robots_vintage" and "chrome" in computed:
                    computed = [t for t in computed if t != "chrome"]
                estilo["leak_terms"] = computed
            estilo.setdefault("prompt_version", 1)
            estilo.setdefault("categoria", str(categoria.get("categoria") or "Estilos"))
            tocados += 1

    if faltan_tipos:
        raise SystemExit(f"tipos sin definición en tipos_personaje.json: {sorted(faltan_tipos)}")

    CATALOGO.write_text(
        json.dumps(catalogo, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"estilos completados: {tocados}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
