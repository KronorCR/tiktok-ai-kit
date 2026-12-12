"""
llm/revisor.py -- Revisor LLM-como-juez (Fase 5).

Evalúa la salida creativa de un paso usando un modelo DISTINTO al que la generó,
para evitar que el modelo se autocalibre. Groq es el juez por defecto (familia
diferente a Gemini).

Rúbrica: JSON corto con score por criterio (1-5), lista de problemas y una
instrucción de corrección lista para pasar a _with_hint.

Uso:
    from llm.revisor import revisar, UMBRAL_MINIMO

    ok, instruccion = revisar("historia", parsed_json, contexto)
    if not ok:
        # regenerar con instruccion como hint
"""
from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

# Umbral mínimo de score promedio para aprobar (escala 1-5)
UMBRAL_MINIMO: float = 3.0

# Número máximo de intentos de regeneración permitidos por el revisor
MAX_REGEN_REVISOR = 1

# Tokens máximos para la respuesta del revisor (rúbrica corta)
MAX_TOKENS_REVISOR = 600

# ---------------------------------------------------------------------------
# Rúbricas por paso
# ---------------------------------------------------------------------------

_RUBRICAS: dict[str, str] = {
    "historia": """Evalúa estas 3 versiones de historia para TikTok. Puntúa 1-5 cada criterio:
1. coherencia_tesis: ¿cada versión demuestra la tesis por un camino distinto?
2. concrecion: ¿la sinopsis nombra objetos, personas y acciones concretas (no "algo imprevisto")?
3. distincion: ¿las 3 versiones son claramente diferentes entre sí?
4. longitud_sinopsis: ¿cada sinopsis tiene entre 70 y 90 palabras?
5. gancho_especifico: ¿el gancho_final menciona algo específico de esa versión?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"coherencia_tesis": N, "concrecion": N, "distincion": N, "longitud_sinopsis": N, "gancho_especifico": N},
  "problemas": ["problema 1", "problema 2"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",

    "personajes": """Evalúa estas fichas de personajes para un video TikTok con IA. Puntúa 1-5 cada criterio:
1. ancla_visual: ¿el ancla_consistencia describe materiales, colores y rasgos concretos (no "personaje interesante")?
2. coherencia_familiar: ¿los personajes de familia comparten rasgos visibles?
3. expresividad: ¿cada personaje tiene una expresión facial concreta (no pose neutra)?
4. prompt_calidad: ¿el prompt_visual_final es suficientemente específico para un generador de imágenes?
5. unicidad: ¿cada personaje es distinguible visualmente de los demás?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"ancla_visual": N, "coherencia_familiar": N, "expresividad": N, "prompt_calidad": N, "unicidad": N},
  "problemas": ["problema 1"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",

    "veo_clips": """Evalúa estos prompts de clips de video para Google Flow / Veo. Puntúa 1-5 cada criterio:
1. identidad_personaje: ¿el bloque IDENTITY LOCK describe materiales y rasgos concretos del personaje?
2. accion_legible: ¿el bloque ACTION AND TIMING tiene beats con timestamps claros?
3. limite_palabras: ¿el diálogo de cada clip tiene 23 palabras o menos?
4. consistencia_escenario: ¿el bloque PLACE describe el escenario con un objeto clave visible?
5. gag_reaccion: ¿hay un gag visual claro y una reacción específica del personaje?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"identidad_personaje": N, "accion_legible": N, "limite_palabras": N, "consistencia_escenario": N, "gag_reaccion": N},
  "problemas": ["problema 1"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",
}


# ---------------------------------------------------------------------------
# Llamada al revisor
# ---------------------------------------------------------------------------

def _llamar_revisor(rubrica: str, contenido_json: str) -> dict[str, Any] | None:
    """Llama al orquestador con el paso 'revisor' y devuelve el JSON de la rúbrica.

    Devuelve None si la llamada falla o la respuesta no es JSON válido.
    """
    try:
        from llm import orchestrator as orch
        from llm.types import LLMRequest

        req = LLMRequest(
            system=rubrica,
            prompt=f"Contenido a evaluar:\n{contenido_json}",
            step_name="revisor",
            temperature=0.1,   # determinismo: queremos una calificación consistente
            max_output_tokens=MAX_TOKENS_REVISOR,
        )
        resp = orch.call("revisor", req)
        raw = (resp.text or "").strip()

        # Limpiar markdown code fences si las hay
        if raw.startswith("```"):
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else raw
            if raw.startswith("json"):
                raw = raw[4:]

        return json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("revisor: fallo al evaluar (%s: %s)", type(exc).__name__, exc)
        return None


def _score_promedio(resultado: dict[str, Any]) -> float:
    """Calcula el score promedio de los criterios."""
    scores = resultado.get("scores") or {}
    valores = [float(v) for v in scores.values() if isinstance(v, (int, float))]
    return sum(valores) / len(valores) if valores else 0.0


# ---------------------------------------------------------------------------
# Función pública
# ---------------------------------------------------------------------------

def revisar(
    paso_id: str,
    parsed: Any,
    contexto: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """Evalúa `parsed` con el revisor LLM.

    Args:
        paso_id:  Nombre del paso ('historia', 'personajes', 'veo_clips').
        parsed:   El JSON devuelto por el paso generador (ya parseado).
        contexto: Contexto adicional para enriquecer la rúbrica (tesis, estilo…).

    Returns:
        (aprobado, instruccion_de_corrección)
        - aprobado=True  → el score promedio ≥ UMBRAL_MINIMO
        - instruccion     → string para pasar a _with_hint en la regeneración
    """
    rubrica = _RUBRICAS.get(paso_id)
    if rubrica is None:
        # Paso sin rúbrica: aprueba siempre
        return True, ""

    # Serializar el contenido generado de forma compacta
    try:
        contenido_json = json.dumps(parsed, ensure_ascii=False, indent=None)[:4000]
    except Exception:  # noqa: BLE001
        return True, ""

    # Enriquecer rúbrica con contexto si está disponible
    if contexto:
        tesis = str(contexto.get("tesis_central") or "")
        estilo = str(contexto.get("estilo_nombre") or "")
        extra = ""
        if tesis:
            extra += f"\nTesis central del video: {tesis}"
        if estilo:
            extra += f"\nEstilo visual: {estilo}"
        if extra:
            rubrica = rubrica + extra

    resultado = _llamar_revisor(rubrica, contenido_json)
    if resultado is None:
        # Fallo del revisor: aprueba para no bloquear el flujo
        logger.warning("revisor: sin respuesta para '%s', paso aprobado por defecto.", paso_id)
        return True, ""

    score = _score_promedio(resultado)
    problemas = resultado.get("problemas") or []
    instruccion = str(resultado.get("instruccion") or "").strip()

    # Si no hay scores válidos la rúbrica no llegó: aprobar por defecto
    scores_validos = [
        v for v in (resultado.get("scores") or {}).values()
        if isinstance(v, (int, float))
    ]
    if not scores_validos:
        logger.warning(
            "revisor '%s': rúbrica sin scores válidos, paso aprobado por defecto.", paso_id
        )
        return True, ""

    logger.info(
        "revisor '%s': score=%.2f (umbral=%.1f) problemas=%d",
        paso_id, score, UMBRAL_MINIMO, len(problemas),
    )

    if score >= UMBRAL_MINIMO:
        return True, instruccion  # instruccion vacía o de mejora menor

    # Score bajo: devolver instrucción para regenerar
    if not instruccion and problemas:
        instruccion = "; ".join(str(p) for p in problemas[:3])

    return False, instruccion or "Revisa y mejora la calidad general del contenido."
