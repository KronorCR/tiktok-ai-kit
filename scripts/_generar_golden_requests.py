"""Genera los archivos golden de build_historia_request y build_personajes_request.

Uso:  python scripts/_generar_golden_requests.py
Los archivos se escriben en tests/golden_requests/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

GOLDEN_DIR = ROOT / "tests" / "golden_requests"
CATALOGO = ROOT / "data" / "estilos_catalogo.json"
ESTILOS_REF = ("animales_marinos", "piedra_preciosa", "pelicula_realista")

# ---- Entradas fijas --------------------------------------------------------

FICHA_FIJA = {
    "tesis_central": "El trabajo duro siempre da frutos.",
    "hook_texto": "¿Quién en la oficina robó el último pastel?",
    "hook_categoria": "pregunta_retorica",
    "arco_emocional": "De detective escéptico a testigo del culpable más insospechado.",
    "mecanismo_original": "migas de chocolate como pistas del ladrón",
    "regla_original": "el detective solo acusa cuando tiene evidencia física directa",
    "personajes": [
        {
            "id": "P1",
            "nombre": "Fresa",
            "rol": "protagonista",
            "edad_aparente": "30",
            "descripcion_visual": "Detective con sombrero de fedora y lupa.",
            "descripcion_completa": "Detective seria con sombrero de fedora, lupa en mano y expresión escéptica.",
        },
        {
            "id": "P2",
            "nombre": "Brócoli",
            "rol": "sospechoso",
            "edad_aparente": "40",
            "descripcion_visual": "Corpulento con traje gris y cara de pocos amigos.",
            "descripcion_completa": "Corpulento con traje gris, cara hosca y brazos cruzados siempre.",
        },
    ],
    "planos": [
        {"inicio": "0:00", "fin": "0:12", "accion": "Fresa llega a la escena del crimen: solo quedan migas."},
        {"inicio": "0:12", "fin": "0:30", "accion": "Fresa interroga a Brócoli; él niega todo."},
        {"inicio": "0:30", "fin": "0:50", "accion": "Mango señala las migas en la solapa de Brócoli."},
        {"inicio": "0:50", "fin": "1:10", "accion": "Brócoli confiesa: era su cumpleaños."},
        {"inicio": "1:10", "fin": "1:30", "accion": "Fresa descubre que el pastel era para ella."},
    ],
}

PROYECTO_FIJO = {
    "ficha_maestra": FICHA_FIJA,
    "version_elegida": {"tesis_central": FICHA_FIJA["tesis_central"]},
    "breakdown": {
        "characters": FICHA_FIJA["personajes"],
        "scenes": [
            {"id": 1, "titulo": "La escena del crimen", "action": "Fresa llega a la bandeja vacía."},
            {"id": 2, "titulo": "El interrogatorio", "action": "Fresa enfrenta a Brócoli."},
            {"id": 3, "titulo": "La evidencia", "action": "Mango señala las migas."},
        ],
    },
    "idioma": "es-419",
}


def _estilos() -> dict[str, dict]:
    data = json.loads(CATALOGO.read_text(encoding="utf-8"))
    plano = {}
    for cat in data:
        for e in (cat.get("estilos") or []):
            plano[e["id"]] = e
    return {eid: plano[eid] for eid in ESTILOS_REF if eid in plano}


def main() -> None:
    from llm.steps import build_historia_request, build_personajes_request

    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    estilos = _estilos()

    for estilo_id, estilo in estilos.items():
        # historia
        req_hist = build_historia_request(
            ficha=FICHA_FIJA,
            estilo_data=estilo,
            excluded_angles=[],
            modo="nueva_historia",
        )
        nombre_hist = f"{estilo_id}__build_historia_sistema.txt"
        (GOLDEN_DIR / nombre_hist).write_text(req_hist.system, encoding="utf-8", newline="\n")
        nombre_hist_u = f"{estilo_id}__build_historia_usuario.txt"
        (GOLDEN_DIR / nombre_hist_u).write_text(req_hist.prompt or "", encoding="utf-8", newline="\n")

        # personajes
        proy = {**PROYECTO_FIJO, "estilo_data": estilo}
        req_pers = build_personajes_request(proyecto=proy)
        nombre_pers = f"{estilo_id}__build_personajes_sistema.txt"
        (GOLDEN_DIR / nombre_pers).write_text(req_pers.system, encoding="utf-8", newline="\n")

    archivos = sorted(p.name for p in GOLDEN_DIR.glob("*.txt"))
    print(f"Generados {len(archivos)} archivos en tests/golden_requests/:")
    for a in archivos:
        print(f"  {a}")


if __name__ == "__main__":
    main()
