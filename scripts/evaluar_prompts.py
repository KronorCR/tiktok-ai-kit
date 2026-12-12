"""scripts/evaluar_prompts.py -- Evaluación offline de versiones de prompts (Fase 7).

Genera historias con el prompt ACTUAL y una VARIANTE opcional, califica cada una
con el revisor LLM-como-juez y muestra una tabla comparativa de scores.

Uso rápido (sin claves, modo dry-run, imprime prompts sin llamar al LLM):
    python scripts/evaluar_prompts.py --dry-run

Uso real (necesita GEMINI_API_KEY y GROQ_API_KEY en .env):
    python scripts/evaluar_prompts.py
    python scripts/evaluar_prompts.py --casos 3
    python scripts/evaluar_prompts.py --csv data/guiones_referencia.csv --casos 5
    python scripts/evaluar_prompts.py --variante variante_historia.txt

Comparar dos versiones de prompt:
    python scripts/evaluar_prompts.py --variante variante_historia.txt --guardar resultados.json

Opciones:
    --dry-run       Imprime los prompts sin llamar al LLM ni al revisor.
    --casos N       Número de fichas a evaluar (default: todas las del CSV o las sintéticas).
    --csv PATH      CSV de referencia (default: data/guiones_referencia.csv).
    --variante PATH Archivo .txt con el texto del `sistema` alternativo para build_historia_request.
                    Si se omite, solo evalúa el prompt actual.
    --paso PASO     Paso a evaluar: historia (default), personajes, veo_clips.
    --guardar PATH  Guarda los resultados en JSON para comparaciones futuras.
    --umbral N      Score mínimo para "aprobado" en la tabla (default: 3.0).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

# Cargar variables de entorno desde .env
_env_path = ROOT / ".env"
if _env_path.exists():
    for _line in _env_path.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            os.environ.setdefault(_k.strip(), _v.strip())


# ---------------------------------------------------------------------------
# Fichas sintéticas (usadas cuando el CSV tiene < 2 casos o no existe)
# ---------------------------------------------------------------------------

FICHAS_SINTETICAS: list[dict[str, Any]] = [
    {
        "titulo_original": "El pegamento en los tacones",
        "tesis_central": "La trampa que pones para otros puede atraparte a ti primero.",
        "hook_categoria": "conflicto",
        "hook_texto": "Mi esposo me engaña en mi propia casa.",
        "arco_emocional": "De víctima silenciosa a autora del caos que expone al infiel.",
        "mecanismo_original": "pegamento ultrafuerte en los tacones rojos",
        "regla_original": "quien se pruebe los zapatos queda atrapado hasta que llegue la dueña",
        "personajes": [
            {"id": "P1", "nombre": "Sofía", "rol": "protagonista", "edad_aparente": "35",
             "descripcion_visual": "Mujer elegante con traje rojo y maletín."},
            {"id": "P2", "nombre": "Bruno", "rol": "antagonista", "edad_aparente": "38",
             "descripcion_visual": "Hombre de negocios con corbata azul marino."},
            {"id": "P3", "nombre": "Laura", "rol": "antagonista_secundario", "edad_aparente": "28",
             "descripcion_visual": "Mujer joven con vestido floral amarillo."},
        ],
        "planos": [
            {"inicio": "0:00", "fin": "0:10", "accion": "Sofía unta pegamento en los tacones rojos y los deja en el vestidor."},
            {"inicio": "0:10", "fin": "0:30", "accion": "Bruno convence a Sofía de salir; ella se va con la maleta."},
            {"inicio": "0:30", "fin": "0:55", "accion": "Laura entra al vestidor, ve el vestido y se prueba los tacones."},
            {"inicio": "0:55", "fin": "1:15", "accion": "Laura no puede quitarse los zapatos; Bruno trae disolvente pero Sofía regresa."},
            {"inicio": "1:15", "fin": "1:35", "accion": "Sofía descubre a Laura atrapada en sus tacones y el plan queda expuesto."},
        ],
        "estilo_id": "drama_humano",
    },
    {
        "titulo_original": "El detective que robó el pastel",
        "tesis_central": "El trabajo duro siempre da frutos, aunque los frutos sean literalmente tuyos.",
        "hook_categoria": "pregunta_retorica",
        "hook_texto": "¿Quién en la oficina se atrevería a robar el último pastel de cumpleaños?",
        "arco_emocional": "De detective escéptico a testigo del culpable más insospechado.",
        "mecanismo_original": "migas de chocolate como pistas del ladrón",
        "regla_original": "el detective solo acusa cuando tiene evidencia física directa",
        "personajes": [
            {"id": "F1", "nombre": "Fresa", "rol": "protagonista", "edad_aparente": "30",
             "descripcion_visual": "Fresa gigante con sombrero de fedora y lupa."},
            {"id": "F2", "nombre": "Brócoli", "rol": "sospechoso", "edad_aparente": "40",
             "descripcion_visual": "Brócoli corpulento con traje gris y cara de pocos amigos."},
            {"id": "F3", "nombre": "Mango", "rol": "testigo", "edad_aparente": "25",
             "descripcion_visual": "Mango tropical con gafas de secretaria y bloc de notas."},
        ],
        "planos": [
            {"inicio": "0:00", "fin": "0:12", "accion": "Fresa llega a la escena del crimen: solo quedan migas en la bandeja."},
            {"inicio": "0:12", "fin": "0:30", "accion": "Fresa interroga a Brócoli; él niega todo con cara de piedra."},
            {"inicio": "0:30", "fin": "0:50", "accion": "Mango señala las migas de chocolate en la solapa de Brócoli."},
            {"inicio": "0:50", "fin": "1:10", "accion": "Brócoli confiesa: era su cumpleaños y nadie más había traído pastel."},
            {"inicio": "1:10", "fin": "1:30", "accion": "Fresa descubre que el pastel era para ella; lo comparten."},
        ],
        "estilo_id": "fruta_disney",
    },
    {
        "titulo_original": "El collar de la abuela",
        "tesis_central": "Un secreto guardado por amor puede destruir lo que intenta proteger.",
        "hook_categoria": "dato_sorprendente",
        "hook_texto": "Mi abuela llevaba el collar de su rival toda la vida.",
        "arco_emocional": "De confusión e indignación a comprensión y perdón.",
        "mecanismo_original": "collar de perlas con nombre grabado de la rival",
        "regla_original": "la abuela nunca hablaría del collar mientras viviera",
        "personajes": [
            {"id": "N1", "nombre": "Clara", "rol": "protagonista", "edad_aparente": "28",
             "descripcion_visual": "Joven con cabello castaño y vestido de luto."},
            {"id": "N2", "nombre": "Abuela Rosa", "rol": "ausente_revelador", "edad_aparente": "80",
             "descripcion_visual": "Anciana elegante en fotografías con collar de perlas."},
            {"id": "N3", "nombre": "Tío Marcos", "rol": "guardián_del_secreto", "edad_aparente": "60",
             "descripcion_visual": "Hombre canoso con traje negro y expresión tensa."},
        ],
        "planos": [
            {"inicio": "0:00", "fin": "0:15", "accion": "Clara encuentra el collar de perlas entre las pertenencias de la abuela."},
            {"inicio": "0:15", "fin": "0:35", "accion": "Lee la inscripción: nombre de una mujer que no es la abuela."},
            {"inicio": "0:35", "fin": "0:55", "accion": "El tío Marcos cierra la caja con violencia y niega saber nada."},
            {"inicio": "0:55", "fin": "1:15", "accion": "Clara encuentra una carta: la abuela guardó el collar para no olvidar su error."},
            {"inicio": "1:15", "fin": "1:35", "accion": "Clara entiende: la abuela usó el collar como penitencia propia, no como trofeo."},
        ],
        "estilo_id": "drama_humano",
    },
    {
        "titulo_original": "El pez que quería volar",
        "tesis_central": "Aspirar a lo imposible revela límites que nunca sabías que tenías.",
        "hook_categoria": "promesa",
        "hook_texto": "Un pez payaso decide aprender a volar antes del amanecer.",
        "arco_emocional": "De determinación ciega a aceptación orgullosa de la propia naturaleza.",
        "mecanismo_original": "aletas modificadas con hojas de alga para simular alas",
        "regla_original": "el pez tiene hasta el amanecer; después el océano se cierra para siempre",
        "personajes": [
            {"id": "M1", "nombre": "Nemo Jr.", "rol": "protagonista", "edad_aparente": "12",
             "descripcion_visual": "Pez payaso naranja con capa de alga verde."},
            {"id": "M2", "nombre": "Pulpa", "rol": "mentor_escéptico", "edad_aparente": "50",
             "descripcion_visual": "Pulpo morado con monóculo y brazos cruzados."},
            {"id": "M3", "nombre": "Coral", "rol": "creyente", "edad_aparente": "10",
             "descripcion_visual": "Pez burbuja transparente con ojos enormes."},
        ],
        "planos": [
            {"inicio": "0:00", "fin": "0:12", "accion": "Nemo Jr. ata hojas de alga a sus aletas y salta desde el arrecife."},
            {"inicio": "0:12", "fin": "0:30", "accion": "Pulpa lo observa con el monóculo y niega con todos sus brazos."},
            {"inicio": "0:30", "fin": "0:50", "accion": "Nemo Jr. alcanza la superficie y salta al aire por tres segundos."},
            {"inicio": "0:50", "fin": "1:10", "accion": "Cae al agua; Coral aplaude desde abajo."},
            {"inicio": "1:10", "fin": "1:30", "accion": "Pulpa lo ayuda a secarse y admite: 'ningún pez había llegado tan lejos'."},
        ],
        "estilo_id": "animales_marinos",
    },
    {
        "titulo_original": "La piedra que no brillaba",
        "tesis_central": "El valor real no necesita que nadie lo vea para existir.",
        "hook_categoria": "demostracion",
        "hook_texto": "Esta piedra opaca vale más que todos los diamantes del escaparate.",
        "arco_emocional": "De ignorada y descartada a reconocida por quien sabe mirar.",
        "mecanismo_original": "piedra de ópalo sin pulir que parece carbón",
        "regla_original": "solo el gemólogo con lupa especial puede ver su valor real",
        "personajes": [
            {"id": "G1", "nombre": "Óp", "rol": "protagonista", "edad_aparente": "20",
             "descripcion_visual": "Gema ópalo oscura sin pulir con reflejos invisibles."},
            {"id": "G2", "nombre": "Zafira", "rol": "antagonista_vanidosa", "edad_aparente": "25",
             "descripcion_visual": "Gema zafiro brillante con corona dorada."},
            {"id": "G3", "nombre": "El Maestro", "rol": "revelador", "edad_aparente": "70",
             "descripcion_visual": "Anciano gemólogo con lupa de aumento y manos temblorosas."},
        ],
        "planos": [
            {"inicio": "0:00", "fin": "0:12", "accion": "Zafira ríe de Óp en el escaparate: 'pareces carbón barato'."},
            {"inicio": "0:12", "fin": "0:30", "accion": "El dueño de la joyería aparta a Óp al cajón de las descartadas."},
            {"inicio": "0:30", "fin": "0:50", "accion": "El Maestro abre el cajón y saca la lupa especial."},
            {"inicio": "0:50", "fin": "1:10", "accion": "La lupa revela miles de colores escondidos en el interior de Óp."},
            {"inicio": "1:10", "fin": "1:30", "accion": "El Maestro la coloca en el centro del escaparate; Zafira queda al fondo."},
        ],
        "estilo_id": "piedra_preciosa",
    },
]


# ---------------------------------------------------------------------------
# Cargar fichas desde CSV
# ---------------------------------------------------------------------------

def _cargar_fichas_csv(csv_path: Path, n: int) -> list[dict[str, Any]]:
    """Lee hasta n fichas del CSV de referencia y las convierte al formato estándar."""
    import csv as _csv

    fichas: list[dict[str, Any]] = []
    if not csv_path.exists():
        return fichas

    with open(csv_path, encoding="utf-8") as f:
        for row in _csv.DictReader(f):
            notas = row.get("notas", "")
            # Parsea notas formato "hook:X|tesis:Y|elemento_viral:Z"
            notas_dict: dict[str, str] = {}
            for parte in notas.split("|"):
                if ":" in parte:
                    k, _, v = parte.partition(":")
                    notas_dict[k.strip()] = v.strip()

            ficha: dict[str, Any] = {
                "titulo_original": row.get("titulo_original", "Sin título"),
                "tesis_central": notas_dict.get("tesis", "Infiere la tesis desde el guion."),
                "hook_categoria": notas_dict.get("hook", "conflicto"),
                "hook_texto": "",
                "arco_emocional": "",
                "mecanismo_original": notas_dict.get("elemento_viral", ""),
                "regla_original": "",
                "personajes": [],
                "planos": [],
                "estilo_id": row.get("estilo", "drama_humano").lower().replace(" ", "_"),
            }
            fichas.append(ficha)
            if len(fichas) >= n:
                break

    return fichas


# ---------------------------------------------------------------------------
# Cargar estilo desde catálogo
# ---------------------------------------------------------------------------

def _cargar_estilo(estilo_id: str) -> dict[str, Any]:
    """Carga la ficha de estilo del catálogo o devuelve un estilo mínimo."""
    try:
        catalogo_path = ROOT / "data" / "estilos_catalogo.json"
        catalogo = json.loads(catalogo_path.read_text(encoding="utf-8"))
        for categoria in catalogo.get("categorias", []):
            for estilo in categoria.get("estilos", []):
                if estilo.get("id") == estilo_id:
                    return estilo
    except Exception:  # noqa: BLE001
        pass
    return {
        "id": estilo_id,
        "nombre": estilo_id.replace("_", " ").title(),
        "style_prompt": "Realistic animation style.",
        "casting_rule": "Mantén a los personajes como son.",
    }


# ---------------------------------------------------------------------------
# Generar una historia con el prompt dado
# ---------------------------------------------------------------------------

def _generar_historia(
    ficha: dict[str, Any],
    estilo_data: dict[str, Any],
    sistema_override: str | None = None,
) -> dict[str, Any] | None:
    """Llama al orquestador para generar 3 versiones de historia.

    Si sistema_override no es None, reemplaza el texto del sistema del request
    con ese texto (para evaluar variantes de prompt).

    Devuelve el parsed_json o None si falla.
    """
    from llm import orchestrator as orch
    from llm.steps import build_historia_request

    req = build_historia_request(
        ficha=ficha,
        estilo_data=estilo_data,
        excluded_angles=[],
        modo="nueva_historia",
        provider="groq",
    )

    if sistema_override is not None:
        req = req._replace(system=sistema_override)

    try:
        resp = orch.call("historia", req, ficha=ficha, version={})
        return resp.parsed_json
    except Exception as exc:  # noqa: BLE001
        print(f"  ⚠  Error al generar historia: {exc}")
        return None


# ---------------------------------------------------------------------------
# Evaluar una historia con el revisor
# ---------------------------------------------------------------------------

def _evaluar(paso_id: str, resultado: Any, contexto: dict[str, Any]) -> dict[str, Any]:
    """Llama al revisor y devuelve scores, score_prom, problemas, instruccion."""
    from llm.revisor import _llamar_revisor, _RUBRICAS, _score_promedio, UMBRAL_MINIMO

    rubrica = _RUBRICAS.get(paso_id, "")
    if not rubrica:
        return {"scores": {}, "score_prom": 0.0, "aprobado": True, "problemas": [], "instruccion": ""}

    tesis = str(contexto.get("tesis_central") or "")
    estilo = str(contexto.get("estilo_nombre") or "")
    if tesis:
        rubrica += f"\nTesis central del video: {tesis}"
    if estilo:
        rubrica += f"\nEstilo visual: {estilo}"

    contenido = json.dumps(resultado, ensure_ascii=False)[:4000]
    resultado_eval = _llamar_revisor(rubrica, contenido)

    if resultado_eval is None:
        return {"scores": {}, "score_prom": 0.0, "aprobado": False, "problemas": ["revisor no respondió"], "instruccion": ""}

    score = _score_promedio(resultado_eval)
    return {
        "scores": resultado_eval.get("scores") or {},
        "score_prom": round(score, 2),
        "aprobado": score >= UMBRAL_MINIMO,
        "problemas": resultado_eval.get("problemas") or [],
        "instruccion": str(resultado_eval.get("instruccion") or ""),
    }


# ---------------------------------------------------------------------------
# Tabla de resultados
# ---------------------------------------------------------------------------

def _imprimir_tabla(filas: list[dict[str, Any]], umbral: float) -> None:
    """Imprime una tabla ASCII con los resultados comparativos."""
    print()
    if not filas:
        print("Sin resultados.")
        return

    # Encabezados dinámicos según si hay variante
    tiene_variante = any(f.get("score_variante") is not None for f in filas)

    sep = "-" * (100 if tiene_variante else 70)
    print(sep)
    cabecera = f"{'Caso':<28} {'Estilo':<18} {'Score actual':>12}"
    if tiene_variante:
        cabecera += f" {'Score variante':>14} {'Delta':>7}"
    cabecera += f"  {'Estado':>8}"
    print(cabecera)
    print(sep)

    for f in filas:
        aprobado = "✅" if f.get("aprobado_actual") else "❌"
        linea = f"{f['titulo']:<28} {f['estilo']:<18} {f['score_actual']:>12.2f}"
        if tiene_variante:
            sv = f.get("score_variante")
            if sv is not None:
                delta = sv - f["score_actual"]
                delta_str = f"{delta:+.2f}"
                linea += f" {sv:>14.2f} {delta_str:>7}"
            else:
                linea += f" {'N/A':>14} {'':>7}"
        linea += f"  {aprobado:>8}"
        print(linea)

    print(sep)

    # Resumen
    n = len(filas)
    aprobados = sum(1 for f in filas if f.get("aprobado_actual"))
    score_medio = sum(f["score_actual"] for f in filas) / n if n else 0.0
    print(f"\nTotal: {n} casos · Aprobados: {aprobados}/{n} · Score medio actual: {score_medio:.2f} (umbral {umbral})")

    if tiene_variante:
        variantes = [f for f in filas if f.get("score_variante") is not None]
        if variantes:
            sv_medio = sum(f["score_variante"] for f in variantes) / len(variantes)
            delta_medio = sv_medio - score_medio
            mejora = sum(1 for f in variantes if (f.get("score_variante") or 0) > f["score_actual"])
            print(f"Score medio variante: {sv_medio:.2f} (delta medio: {delta_medio:+.2f} · mejora en {mejora}/{len(variantes)} casos)")

    print()


# ---------------------------------------------------------------------------
# Dry-run: imprimir prompts sin llamar al LLM
# ---------------------------------------------------------------------------

def _dry_run(fichas: list[dict[str, Any]], paso: str) -> None:
    from llm.steps import build_historia_request

    for i, ficha in enumerate(fichas, 1):
        estilo_data = _cargar_estilo(ficha.get("estilo_id", "drama_humano"))
        print(f"\n{'='*70}")
        print(f"CASO {i}: {ficha['titulo_original']} · estilo: {estilo_data.get('nombre','')}")
        print(f"{'='*70}")

        if paso == "historia":
            req = build_historia_request(
                ficha=ficha,
                estilo_data=estilo_data,
                excluded_angles=[],
                modo="nueva_historia",
                provider="groq",
            )
            print("\n--- SISTEMA ---")
            print(req.system[:800] + ("..." if len(req.system) > 800 else ""))
            print("\n--- USUARIO ---")
            print((req.prompt or "")[:400] + ("..." if len(req.prompt or "") > 400 else ""))
        else:
            print(f"[dry-run no implementado para paso '{paso}']")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="Imprime prompts sin llamar al LLM.")
    parser.add_argument("--casos", type=int, default=0, help="Número de fichas a evaluar (0 = todas).")
    parser.add_argument("--csv", default="data/guiones_referencia.csv", help="CSV de referencia.")
    parser.add_argument("--variante", default="", help="Archivo .txt con el sistema alternativo.")
    parser.add_argument("--paso", default="historia", choices=["historia", "personajes", "veo_clips"],
                        help="Paso a evaluar.")
    parser.add_argument("--guardar", default="", help="Guarda resultados en JSON.")
    parser.add_argument("--umbral", type=float, default=3.0, help="Score mínimo para 'aprobado'.")
    args = parser.parse_args()

    # Cargar fichas
    csv_path = ROOT / args.csv
    n_casos = args.casos if args.casos > 0 else 999
    fichas_csv = _cargar_fichas_csv(csv_path, n_casos)
    fichas = fichas_csv if fichas_csv else []

    # Completar con sintéticas si hacen falta
    sinteticas_restantes = max(0, n_casos - len(fichas)) if args.casos > 0 else len(FICHAS_SINTETICAS)
    fichas += FICHAS_SINTETICAS[:sinteticas_restantes]
    if args.casos > 0:
        fichas = fichas[:args.casos]

    if not fichas:
        print("No hay fichas para evaluar.")
        return

    # Cargar variante de prompt si se pasó
    variante_sistema: str | None = None
    if args.variante:
        v_path = Path(args.variante)
        if not v_path.exists():
            print(f"Error: archivo de variante no encontrado: {args.variante}")
            sys.exit(1)
        variante_sistema = v_path.read_text(encoding="utf-8")
        print(f"Variante cargada desde: {args.variante} ({len(variante_sistema)} chars)")

    if args.dry_run:
        _dry_run(fichas, args.paso)
        return

    # Verificar claves
    gemini_ok = bool(os.environ.get("GEMINI_API_KEY"))
    groq_ok = bool(os.environ.get("GROQ_API_KEY"))
    if not gemini_ok and not groq_ok:
        print("⚠  No se encontró GEMINI_API_KEY ni GROQ_API_KEY. Usa --dry-run para ver los prompts sin llamar al LLM.")
        sys.exit(1)

    print(f"\nEvaluando {len(fichas)} ficha(s) · paso={args.paso} · variante={'sí' if variante_sistema else 'no'}\n")

    filas: list[dict[str, Any]] = []
    todos_resultados: list[dict[str, Any]] = []

    for i, ficha in enumerate(fichas, 1):
        titulo_corto = ficha["titulo_original"][:27]
        estilo_data = _cargar_estilo(ficha.get("estilo_id", "drama_humano"))
        contexto = {
            "tesis_central": ficha.get("tesis_central", ""),
            "estilo_nombre": estilo_data.get("nombre", ""),
        }

        print(f"[{i}/{len(fichas)}] {titulo_corto} · estilo: {contexto['estilo_nombre']}")

        # --- Prompt actual ---
        t0 = time.time()
        resultado_actual = _generar_historia(ficha, estilo_data) if args.paso == "historia" else None
        t_actual = round(time.time() - t0, 1)

        eval_actual: dict[str, Any] = {"scores": {}, "score_prom": 0.0, "aprobado": False, "problemas": [], "instruccion": ""}
        if resultado_actual is not None:
            print(f"  → generado en {t_actual}s, evaluando...")
            eval_actual = _evaluar(args.paso, resultado_actual, contexto)
        else:
            print("  → fallo al generar (prompt actual)")

        # --- Variante ---
        eval_variante: dict[str, Any] | None = None
        if variante_sistema is not None:
            t0 = time.time()
            resultado_variante = _generar_historia(ficha, estilo_data, sistema_override=variante_sistema) if args.paso == "historia" else None
            t_variante = round(time.time() - t0, 1)
            if resultado_variante is not None:
                print(f"  → variante generada en {t_variante}s, evaluando...")
                eval_variante = _evaluar(args.paso, resultado_variante, contexto)
            else:
                print("  → fallo al generar (variante)")

        # Registrar fila
        fila: dict[str, Any] = {
            "titulo": titulo_corto,
            "estilo": estilo_data.get("nombre", "")[:17],
            "score_actual": eval_actual["score_prom"],
            "aprobado_actual": eval_actual["aprobado"],
            "scores_actual": eval_actual["scores"],
            "problemas_actual": eval_actual["problemas"],
        }
        if eval_variante is not None:
            fila["score_variante"] = eval_variante["score_prom"]
            fila["aprobado_variante"] = eval_variante["aprobado"]
            fila["scores_variante"] = eval_variante["scores"]
            fila["problemas_variante"] = eval_variante["problemas"]

        filas.append(fila)
        todos_resultados.append({
            "ficha": titulo_corto,
            "estilo": estilo_data.get("id", ""),
            "eval_actual": eval_actual,
            "eval_variante": eval_variante,
        })

        # Imprimir detalle de problemas
        if eval_actual["problemas"]:
            for p in eval_actual["problemas"]:
                print(f"    ⚠ {p}")
        if eval_variante and eval_variante.get("problemas"):
            for p in eval_variante["problemas"]:
                print(f"    ⚠ [variante] {p}")

    _imprimir_tabla(filas, args.umbral)

    if args.guardar:
        out_path = Path(args.guardar)
        out_path.write_text(
            json.dumps(todos_resultados, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Resultados guardados en: {out_path}")


if __name__ == "__main__":
    main()
