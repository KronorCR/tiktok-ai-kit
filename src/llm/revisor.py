"""
llm/revisor.py -- Revisor LLM-como-juez (Fase 5).

Evalúa la salida creativa de un paso usando un modelo DISTINTO al que la generó,
para evitar que el modelo se autocalibre. Groq es el juez por defecto (familia
diferente a Gemini).

Rúbrica: JSON corto con score por criterio (1-5), lista de problemas y una
instrucción de corrección lista para pasar a _with_hint.

Uso:
    from .revisor import revisar, UMBRAL_MINIMO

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
# 800 en vez de 600: evita cortes en modelos que razonan antes del JSON
MAX_TOKENS_REVISOR = 800

# Schema JSON que el revisor debe devolver (igual para todos los pasos,
# solo cambian las claves de scores). Se construye dinámicamente.
_SCHEMA_SCORES_BASE = {
    "type": "object",
    "properties": {
        "scores": {
            "type": "object",
            "additionalProperties": {"type": "number"},
        },
        "problemas": {
            "type": "array",
            "items": {"type": "string"},
        },
        "instruccion": {"type": "string"},
    },
    "required": ["scores", "problemas", "instruccion"],
}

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

    "veo_clips": """Evalúa estos clips de video generados para Google Flow / Veo.
El JSON contiene una lista de clips, cada uno con: clip_id, lineas (array de diálogos con hablante),
beats (lista de acciones con timestamps), gag_visual, nota_imagen_inicial y prompt_veo (el prompt final ensamblado).
Puntúa 1-5 cada criterio:
1. beats_con_timestamps: ¿los beats tienen timestamps en formato [0s], [3s], etc., con acciones filmables?
2. limite_palabras: ¿el diálogo total de las lineas de cada clip tiene 23 palabras o menos?
3. gag_visual: ¿hay un gag visual concreto descrito con objetos/acción específica?
4. nota_imagen_inicial: ¿la nota de imagen inicial describe una pose o escena concreta?
5. prompt_coherencia: ¿el prompt_veo tiene todos los elementos (personaje, escenario, beats) sin contradicciones?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"beats_con_timestamps": N, "limite_palabras": N, "gag_visual": N, "nota_imagen_inicial": N, "prompt_coherencia": N},
  "problemas": ["problema 1"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",

    "desglose": """Evalúa este desglose escena por escena para TikTok. Puntúa 1-5 cada criterio:
1. coherencia_tesis_y_tono: ¿las escenas mantienen la tesis central y el tono elegido (sin suavizar comedia negra ni thriller)?
2. especies_y_personajes: ¿todos los personajes conservan su ID, nombre y especie/rol sin mezclarse?
3. actuacion_fisica: ¿cada escena tiene acciones físicas concretas con utilería (no solo cabezas parlantes)?
4. dialogo_natural: ¿los diálogos suenan naturales, con subtexto y dentro del límite de palabras?
5. ritmo_y_hook: ¿el hook de inicio atrapa y la progresión entre escenas escala la tensión?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"coherencia_tesis_y_tono": N, "especies_y_personajes": N, "actuacion_fisica": N, "dialogo_natural": N, "ritmo_y_hook": N},
  "problemas": ["problema 1"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",

    "escenarios": """Evalúa estos escenarios enriquecidos para un video vertical 9:16. Puntúa 1-5 cada criterio:
1. fidelidad_personajes_paso4: ¿respeta exactamente las especies, colores y nombres de los personajes sin inventar criaturas nuevas?
2. fidelidad_accion_escena: ¿mantiene la acción y el lugar reales de cada escena sin sustituirlos?
3. profundidad_9_16: ¿describe composición vertical 9:16 con primer plano, zona media despejada y fondo?
4. iluminacion_y_tono: ¿la iluminación y paleta refuerzan el tono de la historia?
5. estilo_sin_fugas: ¿respeta el estilo visual sin mencionar fondo blanco de hoja de personaje?

Responde SOLO con este JSON (sin markdown):
{
  "scores": {"fidelidad_personajes_paso4": N, "fidelidad_accion_escena": N, "profundidad_9_16": N, "iluminacion_y_tono": N, "estilo_sin_fugas": N},
  "problemas": ["problema 1"],
  "instruccion": "Una instrucción corta y concreta para corregir el principal problema."
}""",
}


# ---------------------------------------------------------------------------
# Llamada al revisor
# ---------------------------------------------------------------------------

def _llamar_revisor(rubrica: str, contenido_json: str) -> tuple[dict[str, Any] | None, str]:
    """Llama al orquestador con el paso 'revisor' y devuelve (resultado, proveedor_juez).

    Devuelve (None, "") si la llamada falla o la respuesta no es JSON válido.
    Registra un WARNING visible cuando el parseo falla para que no pase
    silenciosamente como aprobado por defecto.
    """
    try:
        from . import orchestrator as orch
        from .types import LLMRequest

        req = LLMRequest(
            system=rubrica,
            prompt=f"Contenido a evaluar:\n{contenido_json}",
            step_name="revisor",
            temperature=0.1,   # determinismo: queremos una calificación consistente
            max_output_tokens=MAX_TOKENS_REVISOR,
            json_schema=_SCHEMA_SCORES_BASE,  # fuerza estructura en proveedores que lo soportan
        )
        resp = orch.call("revisor", req)
        proveedor_juez = resp.provider or ""
        raw = (resp.text or "").strip()

        # Limpiar markdown code fences si las hay (proveedores que ignoran json_schema)
        if raw.startswith("```"):
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else raw
            if raw.startswith("json"):
                raw = raw[4:]

        try:
            return json.loads(raw), proveedor_juez
        except json.JSONDecodeError as parse_exc:
            logger.warning(
                "revisor: respuesta no es JSON válido (%s). "
                "El paso se aprueba por defecto. Primeros 200 chars: %r",
                parse_exc,
                raw[:200],
            )
            return None, proveedor_juez

    except Exception as exc:  # noqa: BLE001
        logger.warning("revisor: fallo al evaluar (%s: %s)", type(exc).__name__, exc)
        return None, ""


def _score_promedio(resultado: dict[str, Any]) -> float:
    """Calcula el score promedio de los criterios."""
    scores = resultado.get("scores") or {}
    valores = [float(v) for v in scores.values() if isinstance(v, (int, float))]
    return sum(valores) / len(valores) if valores else 0.0


# ---------------------------------------------------------------------------
# Función pública
# ---------------------------------------------------------------------------

def _build_summary_for_review(parsed: Any, paso_id: str) -> str:
    """Construye un resumen estructurado del JSON generado, limitado pero completo.
    
    Para arrays grandes, incluye el conteo total y los primeros 3-5 items completos.
    Para objetos anidados, abrevia campos largos individualmente.
    """
    if not isinstance(parsed, dict):
        # Fallback: serializar completo si no es dict
        full = json.dumps(parsed, ensure_ascii=False, indent=None)
        return full[:4000] if len(full) > 4000 else full
    
    summary = {}
    for key, value in parsed.items():
        if isinstance(value, list):
            # Para arrays grandes: count + primeros N items
            if len(value) > 5:
                summary[key] = {
                    "_count": len(value),
                    "_items": value[:3],
                    "_note": f"... (showing 3 of {len(value)} items)"
                }
            else:
                summary[key] = value
        elif isinstance(value, str) and len(value) > 500:
            # Strings largas: primeros 500 chars
            summary[key] = value[:500] + f"... (truncated, {len(value)} total chars)"
        else:
            summary[key] = value
    
    full = json.dumps(summary, ensure_ascii=False, indent=2)
    return full[:6000] if len(full) > 6000 else full


def revisar(
    paso_id: str,
    parsed: Any,
    contexto: dict[str, Any] | None = None,
    provider_generador: str | None = None,
) -> tuple[bool, str]:
    """Evalúa `parsed` con el revisor LLM.

    Args:
        paso_id:            Nombre del paso ('historia', 'personajes', 'veo_clips').
        parsed:             El JSON devuelto por el paso generador (ya parseado).
        contexto:           Contexto adicional para enriquecer la rúbrica (tesis, estilo…).
        provider_generador: Proveedor que generó el contenido (ej. "gemini", "groq").
                            Si el juez coincide con el generador se registra un WARNING.

    Returns:
        (aprobado, instruccion_de_corrección)
        - aprobado=True  → el score promedio ≥ UMBRAL_MINIMO
        - instruccion     → string para pasar a _with_hint en la regeneración
    """
    from . import config

    rubrica = _RUBRICAS.get(paso_id)
    if rubrica is None:
        # Paso sin rúbrica: aprueba siempre
        return True, ""

    # Sin claves API el juez no puede funcionar: devolver "no evaluado" explícito.
    # Devolvemos True para no bloquear el flujo, pero con instrucción visible.
    if not any([config.GROQ_API_KEY, config.OPENROUTER_API_KEY, config.COHERE_API_KEY]):
        logger.warning(
            "revisor '%s': sin claves API configuradas. "
            "El paso no fue evaluado por el revisor.",
            paso_id,
        )
        return True, "⚠️ Revisor no disponible (sin GROQ_API_KEY). El paso no fue evaluado."

    # Serializar el contenido generado de forma compacta y estructurada
    try:
        contenido_json = _build_summary_for_review(parsed, paso_id)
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

    resultado, proveedor_juez = _llamar_revisor(rubrica, contenido_json)

    # Marca de independencia: warning si juez == generador
    if proveedor_juez and provider_generador:
        if proveedor_juez.lower() == provider_generador.lower():
            logger.warning(
                "revisor '%s': juez y generador son el mismo proveedor (%s). "
                "La evaluación puede no ser independiente.",
                paso_id, proveedor_juez,
            )
        else:
            logger.info(
                "revisor '%s': juez=%s, generador=%s (independientes ✓).",
                paso_id, proveedor_juez, provider_generador,
            )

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


# ===========================================================================
# FASE 5: Validación específica de especies con regeneración automática
# ===========================================================================


def validar_y_corregir_especies(
    breakdown: dict[str, Any],
    version_elegida: dict[str, Any],
) -> tuple[dict[str, Any], bool]:
    """Valida que las especies en el breakdown coincidan con version_elegida.
    
    Si detecta divergencias, genera un hint de corrección automático.
    
    Args:
        breakdown: desglose generado por el LLM
        version_elegida: versión con especies esperadas
    
    Returns:
        (breakdown_corregido, necesita_regeneracion)
        - breakdown_corregido: mismo breakdown si OK, o con hint para regenerar
        - necesita_regeneracion: True si se detectaron divergencias
    """
    from llm.validators import validar_cambios_aplicados
    
    divergencias = validar_cambios_aplicados(version_elegida, breakdown, "")
    divergencias_especies = [
        d for d in divergencias
        if d.get("tipo") == "especie_divergente"
    ]
    
    if not divergencias_especies:
        # Sin divergencias de especies, todo OK
        return breakdown, False
    
    # Construir hint de corrección
    correcciones = []
    for div in divergencias_especies:
        datos = div.get("datos", {})
        personaje_id = datos.get("personaje_id", "?")
        esperado = datos.get("esperado", "")
        encontrado = datos.get("encontrado", "")
        escena_id = datos.get("escena_id", "?")
        
        correcciones.append(
            f"Escena {escena_id}: {personaje_id} debe ser '{esperado}' (no '{encontrado}')"
        )
    
    hint = (
        "⚠️ CORRECCIÓN DE ESPECIES OBLIGATORIA:\n"
        + "\n".join(f"• {c}" for c in correcciones[:5])  # max 5 para no saturar
        + "\n\nCopia las especies EXACTAMENTE de la lista de personajes. "
        "NO inventes sinónimos ni cambies términos."
    )
    
    logger.warning(
        "validar_y_corregir_especies: detectadas %d divergencias de especies. "
        "Se necesita regeneración con hint.",
        len(divergencias_especies)
    )
    
    # Registrar en telemetría
    try:
        from telemetry import registrar_evento
        registrar_evento(
            paso="validar_y_corregir_especies",
            accion="detectar_divergencias",
            datos={
                "num_divergencias": len(divergencias_especies),
                "correcciones": correcciones[:5],
            },
        )
    except Exception:
        pass
    
    return breakdown, True


def revisar_desglose_completo(
    breakdown: dict[str, Any],
    version_elegida: dict[str, Any],
    provider_generador: str = "",
) -> tuple[bool, str]:
    """Revisión completa del desglose: rúbrica general + validación de especies.
    
    Args:
        breakdown: desglose generado
        version_elegida: versión con datos esperados
        provider_generador: proveedor que generó el breakdown
    
    Returns:
        (aprobado, instruccion_de_correccion)
    """
    # 1. Revisión con rúbrica general
    contexto = {
        "tesis_central": version_elegida.get("tesis_central", ""),
        "estilo_nombre": "",  # Se pasa desde pasos_llm si está disponible
    }
    
    aprobado_rubrica, instruccion_rubrica = revisar(
        "desglose",
        breakdown,
        contexto,
        provider_generador=provider_generador
    )
    
    # 2. Validación específica de especies
    _, necesita_regeneracion = validar_y_corregir_especies(breakdown, version_elegida)
    
    if necesita_regeneracion:
        # Prioridad: corregir especies antes que otros problemas
        especies_esperadas = {}
        for p in (version_elegida.get("personajes") or []):
            pid = p.get("id") or p.get("nombre")
            especie = p.get("especie") or p.get("especie_o_tipo") or ""
            if pid and especie:
                especies_esperadas[str(pid)] = especie
        
        hint_especies = (
            "CORRIGE LAS ESPECIES de los personajes:\n"
            + "\n".join(f"  {pid}: {esp}" for pid, esp in especies_esperadas.items())
            + "\n\nUsa EXACTAMENTE estos nombres de especies en TODAS las escenas."
        )
        
        return False, hint_especies
    
    # 3. Si especies OK, devolver resultado de rúbrica general
    return aprobado_rubrica, instruccion_rubrica
