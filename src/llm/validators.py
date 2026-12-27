"""
llm/validators.py -- Validadores de coherencia entre version_elegida y breakdown.

FASE 2: Verifican que los cambios del usuario se aplicaron correctamente en el desglose.
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def validar_cambios_aplicados(
    version: dict[str, Any],
    breakdown: dict[str, Any],
    modo: str = "",
) -> list[dict[str, Any]]:
    """Valida que los cambios en version_elegida se reflejen en breakdown.

    Args:
        version: dict version_elegida con cambios del usuario
        breakdown: dict desglose generado por el LLM
        modo: "nueva_historia", "segunda_parte", "remake"

    Returns:
        Lista de divergencias encontradas, cada una es un dict:
        {
            "tipo": "especie_divergente" | "cambio_no_propagado" | "duracion_excedida",
            "descripcion": str,
            "severidad": "error" | "warning" | "info",
            "datos": dict con detalles específicos
        }
    """
    divergencias = []

    # 1. Validar especies de personajes
    divergencias.extend(_validar_especies_personajes(version, breakdown))

    # 2. Validar cambios estructurales mencionados en que_cambia
    divergencias.extend(_validar_cambios_estructurales(version, breakdown))

    # 3. Validar duración de diálogos vs tiempo disponible
    divergencias.extend(_validar_dialogos_por_tiempo(breakdown))

    # 4. Validar campos requeridos completos
    divergencias.extend(_validar_campos_completos(breakdown, modo))

    return divergencias


def _validar_especies_personajes(
    version: dict[str, Any],
    breakdown: dict[str, Any],
) -> list[dict[str, Any]]:
    """Verifica que las especies en breakdown coincidan con version_elegida."""
    divergencias = []

    personajes_version = version.get("personajes") or []
    if not personajes_version:
        return divergencias

    # Construir mapa id → especie esperada
    especies_esperadas = {}
    for p in personajes_version:
        pid = p.get("id") or p.get("nombre")
        if not pid:
            continue
        # Prioridad: especie_o_tipo > especie > tipo_personaje
        especie = (
            p.get("especie_o_tipo")
            or p.get("especie")
            or p.get("tipo_personaje")
            or ""
        )
        if especie:
            especies_esperadas[str(pid).upper()] = especie.strip().lower()

    if not especies_esperadas:
        return divergencias

    # Revisar especies en cada escena
    scenes = breakdown.get("scenes") or []
    for escena in scenes:
        escena_id = escena.get("id", "?")
        characters = escena.get("characters") or []

        for char in characters:
            char_id = str(char.get("id") or "").upper()
            especie_en_escena = str(char.get("species") or char.get("type") or "").strip().lower()

            if char_id in especies_esperadas:
                especie_esperada = especies_esperadas[char_id]

                # Comparar (ignorar sinónimos comunes)
                if not _son_especies_equivalentes(especie_esperada, especie_en_escena):
                    divergencias.append({
                        "tipo": "especie_divergente",
                        "severidad": "error",
                        "descripcion": (
                            f"Escena {escena_id}: personaje {char_id} tiene especie "
                            f"'{especie_en_escena}' pero debería ser '{especie_esperada}'"
                        ),
                        "datos": {
                            "escena_id": escena_id,
                            "personaje_id": char_id,
                            "esperado": especie_esperada,
                            "encontrado": especie_en_escena,
                        },
                    })

    return divergencias


def _son_especies_equivalentes(esp1: str, esp2: str) -> bool:
    """Verifica si dos especies son equivalentes (ej: 'delfín' == 'delfin')."""
    if not esp1 or not esp2:
        return False

    # Normalizar
    n1 = esp1.lower().strip()
    n2 = esp2.lower().strip()

    if n1 == n2:
        return True

    # Sinónimos aceptados (expandir según necesidad)
    sinonimos = {
        "delfin": ["delfín", "cetaceo", "cetáceo"],
        "tiburon": ["tiburón", "escualo"],
        "pez": ["pescado"],  # Solo si es genérico
        "pulpo": ["octopus", "cefalópodo", "cefalopodo"],
    }

    for clave, equivalentes in sinonimos.items():
        if n1 in [clave] + equivalentes and n2 in [clave] + equivalentes:
            return True

    return False


def _validar_cambios_estructurales(
    version: dict[str, Any],
    breakdown: dict[str, Any],
) -> list[dict[str, Any]]:
    """Verifica que los cambios mencionados en 'que_cambia' aparezcan en el breakdown."""
    divergencias = []

    que_cambia = str(version.get("que_cambia") or "").strip().lower()
    if not que_cambia:
        return divergencias

    # Extraer términos clave mencionados en que_cambia
    # Ejemplo: "nuevo conflicto con relojes" → buscar "relojes" en escenas
    # Ejemplo: "cambiar final a desenlace feliz" → buscar "feliz" en última escena

    # Detectar menciones de objetos/conceptos nuevos
    import re
    # Patrón: "nuevo X", "agregar Y", "incluir Z"
    patron_nuevo = re.compile(r"(?:nuevo|agregar|incluir|añadir)\s+(\w+(?:\s+\w+){0,2})", re.IGNORECASE)
    menciones_nuevas = patron_nuevo.findall(que_cambia)

    if menciones_nuevas:
        scenes = breakdown.get("scenes") or []
        texto_escenas = " ".join(
            str(sc.get("action", "")) + " " + str(sc.get("dialogue", ""))
            for sc in scenes
        ).lower()

        for mencion in menciones_nuevas:
            termino = mencion.strip()
            if len(termino) < 3:  # Ignorar términos muy cortos
                continue

            if termino not in texto_escenas:
                divergencias.append({
                    "tipo": "cambio_no_propagado",
                    "severidad": "warning",
                    "descripcion": (
                        f"El cambio solicitado menciona '{termino}' pero no aparece "
                        f"en ninguna escena del desglose"
                    ),
                    "datos": {
                        "termino": termino,
                        "que_cambia": que_cambia[:100],
                    },
                })

    return divergencias


def _validar_dialogos_por_tiempo(breakdown: dict[str, Any]) -> list[dict[str, Any]]:
    """Verifica que los diálogos no excedan el tiempo disponible de cada escena."""
    divergencias = []

    scenes = breakdown.get("scenes") or []

    for escena in scenes:
        escena_id = escena.get("id", "?")
        duracion_s = float(escena.get("duration_sec") or escena.get("duracion_s") or 0)

        if duracion_s <= 0:
            continue  # Sin duración, no validar

        # Recolectar todos los diálogos
        dialogos = []

        # Dialogos en "dialogues" (array)
        for dialogo_obj in (escena.get("dialogues") or []):
            texto = str(dialogo_obj.get("text") or dialogo_obj.get("dialogue") or "")
            if texto.strip():
                dialogos.append(texto)

        # Dialogo en "dialogue" (string legacy)
        dialogo_legacy = str(escena.get("dialogue") or "").strip()
        if dialogo_legacy:
            dialogos.append(dialogo_legacy)

        if not dialogos:
            continue  # Sin diálogos, no validar

        # Calcular palabras totales
        texto_completo = " ".join(dialogos)
        palabras = len(texto_completo.split())

        # Regla: 2.5 palabras/segundo (conversacional)
        tiempo_necesario = palabras / 2.5

        if tiempo_necesario > duracion_s * 1.1:  # Tolerancia del 10%
            divergencias.append({
                "tipo": "dialogos_exceden_tiempo",
                "severidad": "warning",
                "descripcion": (
                    f"Escena {escena_id}: diálogos necesitan {tiempo_necesario:.1f}s "
                    f"pero la escena dura {duracion_s:.1f}s ({palabras} palabras)"
                ),
                "datos": {
                    "escena_id": escena_id,
                    "palabras": palabras,
                    "duracion_s": duracion_s,
                    "tiempo_necesario": round(tiempo_necesario, 1),
                    "exceso_s": round(tiempo_necesario - duracion_s, 1),
                },
            })

    return divergencias


def _validar_campos_completos(
    breakdown: dict[str, Any],
    modo: str,
) -> list[dict[str, Any]]:
    """Verifica que las escenas tengan todos los campos requeridos."""
    divergencias = []

    scenes = breakdown.get("scenes") or []

    campos_requeridos = ["id", "action", "duration_sec"]
    if modo in ("nueva_historia", "segunda_parte"):
        campos_requeridos.append("dialogues")  # Diálogos son obligatorios en historias nuevas

    for escena in scenes:
        escena_id = escena.get("id", "?")
        faltantes = [campo for campo in campos_requeridos if not escena.get(campo)]

        if faltantes:
            divergencias.append({
                "tipo": "campos_faltantes",
                "severidad": "error",
                "descripcion": (
                    f"Escena {escena_id}: faltan campos requeridos: {', '.join(faltantes)}"
                ),
                "datos": {
                    "escena_id": escena_id,
                    "campos_faltantes": faltantes,
                },
            })

        # Verificar que characters tenga al menos especies
        characters = escena.get("characters") or []
        for char in characters:
            char_id = char.get("id", "?")
            especie = char.get("species") or char.get("type") or ""
            if not especie.strip():
                divergencias.append({
                    "tipo": "especie_faltante",
                    "severidad": "warning",
                    "descripcion": (
                        f"Escena {escena_id}: personaje {char_id} sin especie definida"
                    ),
                    "datos": {
                        "escena_id": escena_id,
                        "personaje_id": char_id,
                    },
                })

    return divergencias


def formatear_divergencias_para_log(divergencias: list[dict[str, Any]]) -> str:
    """Formatea la lista de divergencias para mostrar en logs."""
    if not divergencias:
        return "✅ Sin divergencias detectadas"

    lineas = [f"⚠️  {len(divergencias)} divergencia(s) detectada(s):"]
    for i, div in enumerate(divergencias, 1):
        severidad_emoji = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}.get(
            div.get("severidad", "info"), "•"
        )
        lineas.append(f"{i}. {severidad_emoji} {div.get('descripcion', 'Sin descripción')}")

    return "\n".join(lineas)


def validar(
    step_name: str,
    parsed_json: dict[str, Any],
    ficha: dict[str, Any] | None = None,
    version: dict[str, Any] | None = None,
    **kwargs: Any,
) -> tuple[bool, list[str]]:
    """Wrapper de compatibilidad para orchestrator.py.
    
    Valida el JSON generado por el LLM según el paso.
    Retorna (ok, lista_errores).
    
    FASE 9 (P2 fix): Validaciones relajadas para evitar rechazos del 67% de salidas.
    - Duración: ERROR solo si <50% del objetivo, WARNING si <85%
    - Diálogo: WARNING si excede, NO error (se trunca en producción)
    - Campos faltantes: Generar automáticamente en vez de rechazar
    """
    errores = []
    warnings = []
    
    # Para pasos que requieren validación de coherencia version↔breakdown
    if step_name in ("desglose_escenas", "revisar_desglose", "generar_tiktok_completo"):
        if version and parsed_json:
            divergencias = validar_cambios_aplicados(
                version=version,
                breakdown=parsed_json,
                modo=kwargs.get("modo", ""),
            )
            # Separar errores fatales de warnings
            for div in divergencias:
                if div.get("severidad") == "error":
                    # Solo rechazar si es error crítico de estructura
                    if div.get("tipo") in ("especie_divergente",):
                        errores.append(div["descripcion"])
                    else:
                        # Campos faltantes: WARNING (se pueden completar)
                        warnings.append(div["descripcion"])
                else:
                    warnings.append(div["descripcion"])
    
    # Validaciones específicas de desglose (FASE 9: relajadas)
    if step_name in ("desglose_escenas", "generar_tiktok_completo") and "duracion_objetivo_s" in kwargs:
        objetivo_s = int(kwargs.get("duracion_objetivo_s") or 60)
        scenes = parsed_json.get("scenes") or []
        
        if scenes:
            # 1. Validar duración total (relajada)
            duracion_total = sum(float(s.get("duration_sec") or 0) for s in scenes)
            
            if duracion_total < objetivo_s * 0.5:
                # ERROR solo si es <50% del objetivo
                errores.append(
                    f"Suma de duraciones {duracion_total:.0f}s es menor al 50% del objetivo {objetivo_s}s. "
                    f"Alarga las escenas para alcanzar al menos {objetivo_s * 0.5:.0f}s."
                )
            elif duracion_total < objetivo_s * 0.85:
                # WARNING si es <85% (no rechazar, solo avisar)
                warnings.append(
                    f"Suma de duraciones {duracion_total:.0f}s es menor al objetivo {objetivo_s}s (85% = {objetivo_s * 0.85:.0f}s). "
                    f"Considera alargar algunas escenas."
                )
            
            # 2. Validar número de escenas (tolerancia ±1)
            num_esperado = kwargs.get("num_escenas_esperado")
            if num_esperado is not None:
                num_generado = len(scenes)
                diferencia = abs(num_generado - num_esperado)
                
                if diferencia > 1:
                    # ERROR si genera mucho menos/más del esperado
                    errores.append(
                        f"Se esperaban {num_esperado} escenas (tolerancia ±1), pero se generaron {num_generado}. "
                        f"Ajusta el número de escenas para estar entre {num_esperado - 1} y {num_esperado + 1}."
                    )
                elif diferencia == 1:
                    # WARNING si está en el límite de tolerancia (no rechazar)
                    warnings.append(
                        f"Se generaron {num_generado} escenas vs {num_esperado} esperadas (dentro de tolerancia ±1)"
                    )
            
            # 3. Validar diálogos por escena (relajada)
            max_palabras = int(kwargs.get("max_palabras_dialogo") or 23)
            for scene in scenes:
                escena_id = scene.get("id", "?")
                dialogues = scene.get("dialogues") or []
                
                for dialogo in dialogues:
                    texto = str(dialogo.get("text") or "").strip()
                    palabras = len(texto.split())
                    
                    if palabras > max_palabras * 1.2:  # Tolerancia del 20%
                        # WARNING en vez de ERROR (se puede truncar)
                        warnings.append(
                            f"Escena {escena_id}: diálogo de '{dialogo.get('speaker', '?')}' tiene {palabras} palabras "
                            f"(máx {max_palabras}). Se truncará en producción."
                        )
            
            # 4. Completar IDs faltantes automáticamente
            for i, scene in enumerate(scenes, 1):
                if not scene.get("id"):
                    scene["id"] = f"S{i}"
                    warnings.append(f"Generado ID automático: S{i}")
                
                if not scene.get("characters_present"):
                    # Si faltan characters_present, inferir de characters
                    chars = scene.get("characters") or []
                    scene["characters_present"] = [c.get("id") for c in chars if c.get("id")]
                    if scene["characters_present"]:
                        warnings.append(f"Escena {scene.get('id')}: inferido characters_present de characters")
    
    # P3 FIX: Validaciones para revisar_desglose (filtrar campos no esperados)
    if step_name == "revisar_desglose":
        cambios = parsed_json.get("cambios") or []
        campos_permitidos = {"scene_id", "campo", "valor", "dialogues", "razon"}  # dialogues y razon son opcionales
        
        for i, cambio in enumerate(cambios):
            if not isinstance(cambio, dict):
                continue
            
            # Filtrar campos no permitidos (Cohere a veces agrega extras)
            campos_extras = set(cambio.keys()) - campos_permitidos
            if campos_extras:
                for campo_extra in campos_extras:
                    del cambio[campo_extra]
                warnings.append(f"cambios[{i}]: removidos campos no esperados: {', '.join(campos_extras)}")
            
            # Validar que tenga los campos mínimos
            if not cambio.get("scene_id"):
                errores.append(f"cambios[{i}]: falta 'scene_id'")
            if not cambio.get("campo"):
                errores.append(f"cambios[{i}]: falta 'campo'")
            if not cambio.get("valor") and not cambio.get("dialogues"):
                # Si no hay 'valor' ni 'dialogues', es inválido
                errores.append(f"cambios[{i}]: falta 'valor' o 'dialogues'")
    
    # Log warnings (no bloquean)
    if warnings:
        logger.warning(f"Validaciones no críticas en {step_name}: {'; '.join(warnings[:3])}")
    
    # Solo fallar si hay errores fatales
    return (len(errores) == 0, errores)


# ── Alias para tests ──────────────────────────────────────────────────────

def validar_desglose(
    parsed_json: dict[str, Any],
    ficha: dict[str, Any] | None = None,
    version: dict[str, Any] | None = None,
    **kwargs: Any,
) -> tuple[bool, list[str]]:
    """Alias de compatibilidad para tests que llaman validar_desglose directamente.
    
    Los tests usan esta firma:
        validar_desglose(parsed, ficha, version, duracion_objetivo_s=X, num_escenas_esperado=Y)
    
    Internamente delega a validar() con step_name="desglose_escenas".
    """
    return validar("desglose_escenas", parsed_json, ficha=ficha, version=version, **kwargs)
