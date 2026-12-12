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
                estilo["leak_terms"] = _leak_terms(tipo, tipos)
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
