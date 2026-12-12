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
            estilo.setdefault("casting_rule", base["casting_rule"])
            estilo.setdefault("leak_terms", _leak_terms(tipo, tipos))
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
