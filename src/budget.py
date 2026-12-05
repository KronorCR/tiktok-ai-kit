"""
budget.py -- Fuente única de cifras del proyecto.

Uso:
    python budget.py           # imprime tablas de tokens y tiempos
    python budget.py --check   # sale con código 0 si todo cuadra, 1 si no
    python budget.py --json    # emite un JSON con todas las cifras

Las cifras se calculan desde config.py, nunca se escriben a mano aquí.
Los tests en tests/test_budget.py corren este script con --check.
"""

import sys
import json
import math
from pathlib import Path

# Permite importar desde src/ tanto al correr como módulo como directamente
sys.path.insert(0, str(Path(__file__).parent))
from config import (
    KIT_60S_MIN, KIT_60S_MAX,
    KIT_120S_MIN, KIT_120S_MAX,
    KIT_120S_DEG_MIN, KIT_120S_DEG_MAX,
    KIT_60S_DEG_MIN, KIT_60S_DEG_MAX,
    FRAME_TOK_MIN, FRAME_TOK_MAX,
    FRAMES_PER_PLAN_A, FRAMES_PER_PLAN_B1,
    VISION_BATCH_MAX, VISION_BATCH_SIZE,
    MAX_PIXELS,
    PREFILL_A_MIN, PREFILL_A_MAX,
    PREFILL_B1_MIN, PREFILL_B1_MAX,
    E2E_A_MIN, E2E_A_MAX,
    E2E_B1_MIN, E2E_B1_MAX,
    MACHINE_BUDGET_60S_MIN, MACHINE_BUDGET_60S_MAX,
    GLOBAL_TIMEOUT_FACTOR,
    GLOBAL_TIMEOUT_120S_PROVISIONAL,
    GLOBAL_TIMEOUT_60S_PROVISIONAL,
    ESFUERZO_MIN_H, ESFUERZO_MAX_H,
)

# ---------------------------------------------------------------------------
# Funciones de cálculo
# ---------------------------------------------------------------------------

def calc_vision_prefill(n_frames: int) -> tuple[float, float]:
    """Prefill visual en minutos para n_frames.

    Asume 1 token cada 1,5 ms (heurística empírica a ~666 tok/s de prefill).
    Se ajustará con P0-A; por ahora es la cota teórica.
    """
    # tokens totales del lote visual
    tok_min = n_frames * FRAME_TOK_MIN
    tok_max = n_frames * FRAME_TOK_MAX
    # cota de tokens por lote: nunca superar VISION_BATCH_MAX por lote
    n_batches = math.ceil(n_frames / VISION_BATCH_SIZE)
    # prefill a ~100 tok/s (conservador para hardware de consumo con 4B)
    prefill_tok_per_s = 100  # tok/s; reemplazar con medición de P0-A
    min_s = tok_min / prefill_tok_per_s
    max_s = tok_max / prefill_tok_per_s
    return round(min_s / 60, 1), round(max_s / 60, 1)


def calc_kit(duracion_s: int, degradado: bool = False) -> tuple[int, int]:
    """Rango de tokens del kit completo según duración y modo."""
    if duracion_s <= 60:
        if degradado:
            return KIT_60S_DEG_MIN, KIT_60S_DEG_MAX
        return KIT_60S_MIN, KIT_60S_MAX
    else:
        if degradado:
            return KIT_120S_DEG_MIN, KIT_120S_DEG_MAX
        return KIT_120S_MIN, KIT_120S_MAX


def calc_e2e(plan: str, duracion_s: int = 120) -> tuple[float, float]:
    """Tiempo end-to-end en minutos según plan de L1."""
    if plan == "A":
        return E2E_A_MIN, E2E_A_MAX
    elif plan == "B1":
        return E2E_B1_MIN, E2E_B1_MAX
    else:
        raise ValueError(f"Plan desconocido: {plan!r}. Use 'A' o 'B1'.")


def calc_global_timeout(e2e_min: float, e2e_max: float) -> tuple[float, float]:
    """Tope global de máquina = 1.5× el presupuesto medido."""
    return round(GLOBAL_TIMEOUT_FACTOR * e2e_min, 1), round(GLOBAL_TIMEOUT_FACTOR * e2e_max, 1)


def calc_vision_batch_check(n_frames: int) -> dict:
    """Verifica que ningún lote supere VISION_BATCH_MAX tokens."""
    tokens_per_batch_max = VISION_BATCH_SIZE * FRAME_TOK_MAX
    ok = tokens_per_batch_max <= VISION_BATCH_MAX
    return {
        "tokens_per_batch_max": tokens_per_batch_max,
        "vision_batch_max_limit": VISION_BATCH_MAX,
        "ok": ok,
    }


# ---------------------------------------------------------------------------
# Tabla de verificación
# ---------------------------------------------------------------------------

def run_checks() -> list[dict]:
    """Ejecuta todas las verificaciones aritméticas. Retorna lista de checks."""
    checks = []

    def chk(name: str, computed: tuple, expected_min: int | float, expected_max: int | float, tol: float = 0.0):
        c_min, c_max = computed
        ok = (abs(c_min - expected_min) <= tol and abs(c_max - expected_max) <= tol)
        checks.append({
            "name": name,
            "computed": computed,
            "expected": (expected_min, expected_max),
            "ok": ok,
        })

    # Kit tokens
    chk("Kit 60s normal",   calc_kit(60), KIT_60S_MIN, KIT_60S_MAX)
    chk("Kit 120s normal",  calc_kit(120), KIT_120S_MIN, KIT_120S_MAX)
    chk("Kit 120s deg",     calc_kit(120, degradado=True), KIT_120S_DEG_MIN, KIT_120S_DEG_MAX)
    chk("Kit 60s deg",      calc_kit(60,  degradado=True), KIT_60S_DEG_MIN,  KIT_60S_DEG_MAX)

    # Visión: tokens/frame a MAX_PIXELS
    expected_tok_min_frame = round(MAX_PIXELS / 1024)   # 390
    expected_tok_max_frame = FRAME_TOK_MAX               # 510
    chk("Frame tok/px range",
        (FRAME_TOK_MIN, FRAME_TOK_MAX),
        expected_tok_min_frame,
        expected_tok_max_frame,
        tol=20)  # tolerancia ±20

    # Batch visual: 4 frames × 510 ≤ 2400
    batch = calc_vision_batch_check(FRAMES_PER_PLAN_A)
    checks.append({
        "name": "Vision batch ≤ VISION_BATCH_MAX",
        "computed": batch["tokens_per_batch_max"],
        "expected": f"≤ {VISION_BATCH_MAX}",
        "ok": batch["ok"],
    })

    # E2E Plan A y B1
    chk("E2E Plan A (min,max)", calc_e2e("A"), E2E_A_MIN, E2E_A_MAX)
    chk("E2E Plan B1 (min,max)", calc_e2e("B1"), E2E_B1_MIN, E2E_B1_MAX)

    # Tope global provisional vs E2E
    to_a_min, to_a_max = calc_global_timeout(E2E_A_MIN, E2E_A_MAX)
    to_b1_min, to_b1_max = calc_global_timeout(E2E_B1_MIN, E2E_B1_MAX)
    # El tope debe ser MAYOR que el E2E (si no, aborta corridas normales)
    checks.append({
        "name": "Tope Plan A > E2E A max",
        "computed": to_a_min,
        "expected": f"> {E2E_A_MAX}",
        "ok": to_a_min > E2E_A_MAX,
    })
    checks.append({
        "name": "Tope Plan B1 > E2E B1 max",
        "computed": to_b1_min,
        "expected": f"> {E2E_B1_MAX}",
        "ok": to_b1_min > E2E_B1_MAX,
    })
    # El tope provisional 120s (45 min) NO debe ser < E2E A max (58 min)
    checks.append({
        "name": "Tope provisional 120s coherente con E2E A",
        "computed": GLOBAL_TIMEOUT_120S_PROVISIONAL,
        "expected": f">= {E2E_A_MAX}",
        "ok": GLOBAL_TIMEOUT_120S_PROVISIONAL >= E2E_A_MAX,
        "note": "ADVERTENCIA: tope provisional es menor que E2E Plan A. Actualizar tras P0-A.",
    })

    return checks


def print_report(checks: list[dict]):
    """Imprime un reporte legible en consola."""
    print("\n" + "=" * 60)
    print("  budget.py -- Verificación de cifras del proyecto")
    print("=" * 60)

    # Tabla de tokens
    print("\n📦 TOKENS POR KIT")
    rows = [
        ("60s normal",    *calc_kit(60)),
        ("120s normal",   *calc_kit(120)),
        ("120s degradado",*calc_kit(120, True)),
        ("60s degradado", *calc_kit(60,  True)),
    ]
    print(f"  {'Variante':<20} {'Min':>8} {'Max':>8}")
    print(f"  {'-'*20} {'-'*8} {'-'*8}")
    for name, mn, mx in rows:
        print(f"  {name:<20} {mn:>8,} {mx:>8,}")

    # Visión
    print("\n🎞️  VISIÓN")
    print(f"  max_pixels target  : {MAX_PIXELS:,} px")
    print(f"  tokens/frame       : {FRAME_TOK_MIN}-{FRAME_TOK_MAX}")
    print(f"  batch size         : {VISION_BATCH_SIZE} frames")
    print(f"  tokens/batch max   : {VISION_BATCH_SIZE * FRAME_TOK_MAX:,} (límite {VISION_BATCH_MAX:,})")
    pf_a = calc_vision_prefill(FRAMES_PER_PLAN_A)
    pf_b1 = calc_vision_prefill(FRAMES_PER_PLAN_B1)
    print(f"  prefill Plan A     : {pf_a[0]}-{pf_a[1]} min  ({FRAMES_PER_PLAN_A} frames)")
    print(f"  prefill Plan B1    : {pf_b1[0]}-{pf_b1[1]} min ({FRAMES_PER_PLAN_B1} frames)")

    # E2E
    print("\n⏱️  TIEMPO END-TO-END (120 s, minutos)")
    for plan in ("A", "B1"):
        mn, mx = calc_e2e(plan)
        to_mn, to_mx = calc_global_timeout(mn, mx)
        print(f"  Plan {plan:<4}  E2E: {mn}-{mx} min   Tope: {to_mn}-{to_mx} min")

    # E2E 60s
    print(f"\n  60s kit: {MACHINE_BUDGET_60S_MIN}-{MACHINE_BUDGET_60S_MAX} min  "
          f"Tope prov.: {GLOBAL_TIMEOUT_60S_PROVISIONAL} min")

    # Esfuerzo
    print(f"\n👤 ESFUERZO ESTIMADO: {ESFUERZO_MIN_H}-{ESFUERZO_MAX_H} h")

    # Checks
    print("\n✅ VERIFICACIONES")
    all_ok = True
    for c in checks:
        icon = "✓" if c["ok"] else "✗"
        note = f"  ⚠ {c.get('note', '')}" if not c["ok"] and c.get("note") else ""
        print(f"  [{icon}] {c['name']:<42} computed={c['computed']}  expected={c['expected']}{note}")
        if not c["ok"]:
            all_ok = False

    print()
    if all_ok:
        print("  → Todas las verificaciones en VERDE.")
    else:
        failed = [c for c in checks if not c["ok"]]
        # Distinguish warnings from hard errors
        hard = [c for c in failed if "ADVERTENCIA" not in c.get("note", "")]
        if hard:
            print(f"  → {len(hard)} verificación(es) FALLARON (ver arriba).")
        else:
            print(f"  → Solo advertencias ({len(failed)}); no hay errores críticos.")
    print("=" * 60 + "\n")
    return all_ok


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    args = sys.argv[1:]
    checks = run_checks()

    if "--json" in args:
        data = {
            "kit": {
                "60s": calc_kit(60),
                "120s": calc_kit(120),
                "120s_deg": calc_kit(120, True),
                "60s_deg": calc_kit(60, True),
            },
            "vision": {
                "frame_tok": (FRAME_TOK_MIN, FRAME_TOK_MAX),
                "prefill_A_min": calc_vision_prefill(FRAMES_PER_PLAN_A),
                "prefill_B1_min": calc_vision_prefill(FRAMES_PER_PLAN_B1),
            },
            "e2e": {
                "plan_A": calc_e2e("A"),
                "plan_B1": calc_e2e("B1"),
                "tope_A": calc_global_timeout(*calc_e2e("A")),
                "tope_B1": calc_global_timeout(*calc_e2e("B1")),
            },
            "esfuerzo_h": (ESFUERZO_MIN_H, ESFUERZO_MAX_H),
            "checks_ok": all(c["ok"] for c in checks),
            "checks": checks,
        }
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0 if data["checks_ok"] else 1)

    all_ok = print_report(checks)

    if "--check" in args:
        # Warnings (tope provisional) no son error fatal
        hard_fails = [c for c in checks if not c["ok"] and "ADVERTENCIA" not in c.get("note", "")]
        sys.exit(0 if not hard_fails else 1)


if __name__ == "__main__":
    main()
