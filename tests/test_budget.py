"""
test_budget.py -- Verifica que budget.py --check salga con código 0.
Correr: pytest tests/test_budget.py -v
"""

import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).parent.parent / "src"


def test_budget_check_passes():
    """budget.py --check debe salir con código 0 (sin errores críticos)."""
    result = subprocess.run(
        [sys.executable, str(SRC / "budget.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"budget.py --check falló (rc={result.returncode}):\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )


def test_budget_json_output():
    """budget.py --json debe emitir JSON válido con checks_ok=true."""
    import json

    result = subprocess.run(
        [sys.executable, str(SRC / "budget.py"), "--json"],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert "kit" in data
    assert "e2e" in data
    assert "checks" in data
    # Ningún check con hard error
    hard_fails = [
        c for c in data["checks"]
        if not c["ok"] and "ADVERTENCIA" not in str(c.get("note", ""))
    ]
    assert hard_fails == [], f"Checks con error crítico: {hard_fails}"


def test_kit_120s_sums():
    """Los rangos de kit cuadran con la suma manual de los componentes (§3.4.2 de v10)."""
    # 450-900 + 1100 + 3250 + 500 + 5600 + 1400 = 12300-12750
    expected_min = 450 + 1100 + 3250 + 500 + 5600 + 1400
    expected_max = 900 + 1100 + 3250 + 500 + 5600 + 1400
    from src.budget import calc_kit
    mn, mx = calc_kit(120)
    assert mn == expected_min, f"Kit 120s min: esperado {expected_min}, obtenido {mn}"
    assert mx == expected_max, f"Kit 120s max: esperado {expected_max}, obtenido {mx}"


def test_kit_60s_sums():
    """Kit 60 s: 450-900 + 1100 + 1950 + 500 + 2800 + 1400 = 8200-8650."""
    expected_min = 450 + 1100 + 1950 + 500 + 2800 + 1400
    expected_max = 900 + 1100 + 1950 + 500 + 2800 + 1400
    from src.budget import calc_kit
    mn, mx = calc_kit(60)
    assert mn == expected_min, f"Kit 60s min: esperado {expected_min}, obtenido {mn}"
    assert mx == expected_max, f"Kit 60s max: esperado {expected_max}, obtenido {mx}"


def test_vision_batch_within_limit():
    """4 frames × FRAME_TOK_MAX no debe superar VISION_BATCH_MAX."""
    from src.budget import calc_vision_batch_check
    from src.config import FRAMES_PER_PLAN_A
    result = calc_vision_batch_check(FRAMES_PER_PLAN_A)
    assert result["ok"], (
        f"Batch visual excede el límite: {result['tokens_per_batch_max']} > {result['vision_batch_max_limit']}"
    )


def test_global_timeout_exceeds_e2e():
    """El tope de tiempo (1.5×E2E) debe ser mayor que el E2E máximo para ambos planes."""
    from src.budget import calc_e2e, calc_global_timeout
    for plan in ("A", "B1"):
        mn, mx = calc_e2e(plan)
        to_mn, _ = calc_global_timeout(mn, mx)
        assert to_mn > mx, (
            f"Plan {plan}: tope {to_mn} no supera E2E max {mx}. "
            "Una corrida normal dispararía el tope."
        )
