"""
scene_segmenter.py -- Segmenta un guion en bloques (hook / escena / re_hook / cta).

Entrada : segmentos de transcriber.py + duración objetivo del guion (s).
Salida  : list[BloqueGuion] (schemas.py), listo para alimentar a L2.

Estructura generada
  - bloque 0            : hook, SIEMPRE HOOK_BLOCK_DURATION_S (4 s).
  - bloques intermedios : escena (FLOW_DURATIONS: 4/6/8 s) y re_hook
                          (REHOOK_BLOCK_DURATIONS: 4/6/8 s).
  - último bloque       : cta, 4 s.

Re-hooks
  - Cantidad: max(floor((dur-15)/30), ceil(total * REHOOK_DENSITY) - 1).
    La primera cota replica la fórmula de schemas._validar_rehooks; la segunda
    garantiza ~1 re-hook cada 30 s.
  - Posición: equiespaciados; cada uno puede desplazarse hasta
    ±REHOOK_ALIGN_TOL_S para alinearse con un límite de segmento de la
    transcripción, siempre respetando REHOOK_FIRST_MAX_S,
    REHOOK_LAST_TO_END_MAX_S, REHOOK_MIN_GAP_S y REHOOK_MAX_GAP_S.

Duración total
  Todos los bloques son pares (4/6/8), así que si la duración objetivo es impar
  el total queda en objetivo ±1 (siempre dentro de ±DURACION_TOLERANCIA_S).

Texto
  texto_es de cada bloque es la transcripción fuente mapeada
  proporcionalmente a la línea de tiempo del guion (contexto para L2).

Errores
  - ValueError           : duración fuera de [DURACION_MIN_S, DURACION_MAX_S] o plan inválido.
  - SupervisorError      : ERR_ORDER_BLOCKS si no se puede construir una estructura
                           válida o si _validar_rehooks la rechaza.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from functools import lru_cache
from typing import Any, Optional

import config as cfg
from preprocessor import PLANES_VALIDOS
from schemas import BloqueGuion, _validar_rehooks
from supervisor import SupervisorError

# ---------------------------------------------------------------------------
# Parámetros (config.py aún no define algunos; se leen de ahí si existen)
# ---------------------------------------------------------------------------
CTA_BLOCK_DURATION_S: int = getattr(cfg, "CTA_BLOCK_DURATION_S", 4)
DURACION_TOLERANCIA_S: int = getattr(cfg, "DURACION_TOLERANCIA_S", 3)

ESCENA_DURATIONS: tuple[int, ...] = tuple(sorted(cfg.FLOW_DURATIONS))
REHOOK_DURATIONS: tuple[int, ...] = tuple(sorted(cfg.REHOOK_BLOCK_DURATIONS))

# Límites de longitud de los campos de BloqueGuion
TEXTO_MAX_CHARS = 500
REHOOK_TEXTO_MAX_CHARS = 200

# Fórmula de densidad mínima de schemas._validar_rehooks: floor((dur - 15) / 30)
_N_MIN_OFFSET_S = 15
_N_MIN_PERIODO_S = 30


# ---------------------------------------------------------------------------
# Validación de argumentos
# ---------------------------------------------------------------------------

def _validar_plan(plan: str) -> str:
    p = str(plan).upper()
    if p not in PLANES_VALIDOS:
        raise ValueError(f"Plan desconocido: {plan!r} (válidos: {PLANES_VALIDOS})")
    return p


def _validar_duracion(duracion_objetivo_s: int) -> int:
    d = duracion_objetivo_s
    if isinstance(d, bool) or not isinstance(d, int):
        raise ValueError(f"duracion_objetivo_s debe ser un entero (recibido {d!r})")
    if not (cfg.DURACION_MIN_S <= d <= cfg.DURACION_MAX_S):
        raise ValueError(
            f"duracion_objetivo_s={d} fuera de rango "
            f"[{cfg.DURACION_MIN_S}, {cfg.DURACION_MAX_S}] s"
        )
    return d


# ---------------------------------------------------------------------------
# Partición de huecos en escenas
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _partir(total: int, permitidas: tuple[int, ...]) -> Optional[tuple[int, ...]]:
    """
    Descompone `total` en duraciones de `permitidas` (programación dinámica).
    Minimiza la desviación cuadrática respecto a la duración central, de modo que
    las escenas queden equilibradas (p. ej. 18 -> 6+6+6). Devuelve None si `total`
    no es alcanzable (p. ej. 2 con 4/6/8) o es <= 0.
    """
    if total <= 0 or not permitidas:
        return None
    ideal = permitidas[len(permitidas) // 2]
    mejor: dict[int, tuple[int, tuple[int, ...]]] = {0: (0, ())}
    for s in range(1, total + 1):
        elegido: Optional[tuple[int, tuple[int, ...]]] = None
        for d in permitidas:
            previo = mejor.get(s - d)
            if previo is None:
                continue
            costo = previo[0] + (d - ideal) ** 2
            if elegido is None or costo < elegido[0]:
                elegido = (costo, previo[1] + (d,))
        if elegido is not None:
            mejor[s] = elegido
    hallado = mejor.get(total)
    return hallado[1] if hallado else None


def _escenas(hueco_s: int) -> tuple[int, ...]:
    """Duraciones de las escenas que llenan un hueco (0 -> ninguna)."""
    if hueco_s == 0:
        return ()
    partes = _partir(hueco_s, ESCENA_DURATIONS)
    if partes is None:
        raise SupervisorError(
            "ERR_ORDER_BLOCKS",
            f"No se puede llenar un hueco de {hueco_s} s con escenas de {ESCENA_DURATIONS} s",
        )
    return partes


# ---------------------------------------------------------------------------
# Duración total y número de re-hooks
# ---------------------------------------------------------------------------

def _elegir_total(objetivo_s: int) -> int:
    """Total alcanzable más cercano al objetivo (preferencia: exacto, luego -1, +1, ...)."""
    fijos = cfg.HOOK_BLOCK_DURATION_S + CTA_BLOCK_DURATION_S
    deltas = [0]
    for k in range(1, DURACION_TOLERANCIA_S + 1):
        deltas += [-k, k]
    for delta in deltas:
        total = objetivo_s + delta
        if _partir(total - fijos, ESCENA_DURATIONS) is not None:
            return total
    raise SupervisorError(
        "ERR_ORDER_BLOCKS",
        f"No hay combinación de bloques que sume {objetivo_s} ±{DURACION_TOLERANCIA_S} s",
    )


def _n_rehooks(objetivo_s: int, total_s: int) -> int:
    n_min = max(0, math.floor((objetivo_s - _N_MIN_OFFSET_S) / _N_MIN_PERIODO_S))
    periodo = max(1, round(1 / cfg.REHOOK_DENSITY))
    n_densidad = max(0, -(-total_s // periodo) - 1)  # ceil(total / periodo) - 1
    return max(n_min, n_densidad)


# ---------------------------------------------------------------------------
# Segmentos de la transcripción
# ---------------------------------------------------------------------------

def _campo(seg: Any, *nombres: str) -> Any:
    """Lee un campo de un dict o de un objeto, probando varios nombres."""
    for nombre in nombres:
        valor = seg.get(nombre) if isinstance(seg, Mapping) else getattr(seg, nombre, None)
        if valor is not None:
            return valor
    return None


def _normalizar_segmentos(segmentos: Optional[list]) -> list[tuple[float, float, str]]:
    """Devuelve [(inicio_s, fin_s, texto)] ordenado; descarta segmentos inválidos."""
    salida: list[tuple[float, float, str]] = []
    for seg in segmentos or []:
        ini = _campo(seg, "start", "inicio")
        fin = _campo(seg, "end", "fin")
        if ini is None or fin is None:
            continue
        try:
            s, e = float(ini), float(fin)
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(s) and math.isfinite(e)) or s < 0 or e <= s:
            continue
        texto = " ".join(str(_campo(seg, "text", "texto") or "").split())
        salida.append((s, e, texto))
    salida.sort(key=lambda x: x[0])
    return salida


def _limites_destino(
    segs: list[tuple[float, float, str]], factor: float, total_s: int
) -> list[float]:
    """Inicios/fines de segmento llevados a la línea de tiempo del guion."""
    if factor <= 0:
        return []
    limites: set[float] = set()
    for s, e, _ in segs:
        for x in (s * factor, e * factor):
            if 0 < x < total_s:
                limites.add(x)
    return sorted(limites)


def _recortar(texto: str, max_chars: int) -> str:
    """Recorta en límite de palabra a <= max_chars, añadiendo '…' si hubo corte."""
    texto = " ".join(texto.split())
    if len(texto) <= max_chars:
        return texto
    corte = texto[: max_chars - 1]
    espacio = corte.rfind(" ")
    if espacio > max_chars // 2:
        corte = corte[:espacio]
    return corte.rstrip(" ,;:.") + "…"


# ---------------------------------------------------------------------------
# Colocación de re-hooks
# ---------------------------------------------------------------------------

def _dist_limite(t: float, limites: list[float]) -> float:
    return min((abs(t - b) for b in limites), default=float("inf"))


def _inicio_valido(
    t: int,
    i: int,
    n: int,
    cursor: int,
    t_prev: Optional[int],
    total_s: int,
    objetivo_s: int,
) -> bool:
    """¿Puede el re-hook nº i (1-based) empezar en t? Hay que poder llenar [cursor, t) con escenas."""
    if _partir(t - cursor, ESCENA_DURATIONS) is None:
        return False
    if i == 1 and t > cfg.REHOOK_FIRST_MAX_S:
        return False
    if t_prev is not None and not (cfg.REHOOK_MIN_GAP_S <= t - t_prev <= cfg.REHOOK_MAX_GAP_S):
        return False
    if i == n and max(total_s, objetivo_s) - t > cfg.REHOOK_LAST_TO_END_MAX_S:
        return False
    return True


def _rehook_cabe(t: int, r: int, i: int, n: int, inicio_cta: int) -> bool:
    fin = t + r
    if fin > inicio_cta:
        return False
    if i == n:  # el hueco hasta el CTA debe poder llenarse con escenas (o ser 0)
        resto = inicio_cta - fin
        return resto == 0 or _partir(resto, ESCENA_DURATIONS) is not None
    return True


def _ubicar_rehooks(
    total_s: int, objetivo_s: int, n: int, limites: list[float]
) -> list[tuple[int, int]]:
    """Devuelve [(inicio_s, duracion_s)] de los n re-hooks."""
    if n <= 0:
        return []

    tol = int(cfg.REHOOK_ALIGN_TOL_S)
    inicio_cta = total_s - CTA_BLOCK_DURATION_S
    ref_r = REHOOK_DURATIONS[len(REHOOK_DURATIONS) // 2]
    orden_r = sorted(REHOOK_DURATIONS, key=lambda r: (abs(r - ref_r), r))

    colocados: list[tuple[int, int]] = []
    cursor = cfg.HOOK_BLOCK_DURATION_S
    t_prev: Optional[int] = None

    for i in range(1, n + 1):
        ideal = round(i * total_s / (n + 1))
        # Preferir el candidato alineado con un límite de segmento (si hay uno a <= tol s);
        # si no, el más cercano al punto equiespaciado.
        candidatos = sorted(
            range(ideal - tol, ideal + tol + 1),
            key=lambda t: (min(_dist_limite(t, limites), tol + 1), abs(t - ideal), t),
        )
        elegido: Optional[tuple[int, int]] = None
        for t in candidatos:
            if not _inicio_valido(t, i, n, cursor, t_prev, total_s, objetivo_s):
                continue
            for r in orden_r:
                if _rehook_cabe(t, r, i, n, inicio_cta):
                    elegido = (t, r)
                    break
            if elegido is not None:
                break
        if elegido is None:
            raise SupervisorError(
                "ERR_ORDER_BLOCKS",
                f"No se pudo ubicar el re-hook {i}/{n} (ideal {ideal} s, total {total_s} s)",
            )
        colocados.append(elegido)
        t_prev, cursor = elegido[0], elegido[0] + elegido[1]

    return colocados


# ---------------------------------------------------------------------------
# Construcción de bloques
# ---------------------------------------------------------------------------

def _armar_plantilla(total_s: int, colocados: list[tuple[int, int]]) -> list[tuple[str, int]]:
    """Lista de (tipo, duracion_s) en orden: hook, escenas/re-hooks, cta."""
    plantilla: list[tuple[str, int]] = [("hook", cfg.HOOK_BLOCK_DURATION_S)]
    cursor = cfg.HOOK_BLOCK_DURATION_S
    for t, r in colocados:
        plantilla += [("escena", d) for d in _escenas(t - cursor)]
        plantilla.append(("re_hook", r))
        cursor = t + r
    resto = total_s - CTA_BLOCK_DURATION_S - cursor
    plantilla += [("escena", d) for d in _escenas(resto)]
    plantilla.append(("cta", CTA_BLOCK_DURATION_S))
    return plantilla


def _textos_por_bloque(
    plantilla: list[tuple[str, int]],
    segs: list[tuple[float, float, str]],
    factor: float,
) -> list[Optional[str]]:
    """Asigna cada segmento al bloque donde cae su punto medio (tiempo mapeado)."""
    n = len(plantilla)
    if factor <= 0 or not segs:
        return [None] * n

    fines: list[int] = []
    acumulado = 0
    for _, dur in plantilla:
        acumulado += dur
        fines.append(acumulado)

    partes: list[list[str]] = [[] for _ in range(n)]
    for s, e, texto in segs:
        if not texto:
            continue
        medio = (s + e) / 2 * factor
        idx = next((k for k, fin in enumerate(fines) if medio < fin), n - 1)
        partes[idx].append(texto)

    return [_recortar(" ".join(p), TEXTO_MAX_CHARS) if p else None for p in partes]


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def segmentar(
    segmentos: list[dict],
    duracion_objetivo_s: int,
    plan: str = "B1",
) -> list[BloqueGuion]:
    """
    Convierte los segmentos de la transcripción en la lista de bloques del guion.

    segmentos           : salida de transcriber.py (dicts con start/end/text; también
                          se aceptan inicio/fin/texto). Puede estar vacía.
    duracion_objetivo_s : duración del guion a generar, en [DURACION_MIN_S, DURACION_MAX_S].
    plan                : "A" | "B1" | "B2". Solo se valida; no cambia la estructura.

    La duración del vídeo fuente se infiere del fin del último segmento y sólo se usa
    para mapear el texto y los límites de segmento a la línea de tiempo del guion.
    """
    _validar_plan(plan)
    objetivo = _validar_duracion(duracion_objetivo_s)

    total = _elegir_total(objetivo)

    segs = _normalizar_segmentos(segmentos)
    dur_fuente = max((e for _, e, _ in segs), default=0.0)
    factor = total / dur_fuente if dur_fuente > 0 else 0.0
    limites = _limites_destino(segs, factor, total)

    n = _n_rehooks(objetivo, total)
    colocados = _ubicar_rehooks(total, objetivo, n, limites)
    plantilla = _armar_plantilla(total, colocados)
    textos = _textos_por_bloque(plantilla, segs, factor)

    bloques: list[BloqueGuion] = []
    for pos, ((tipo, dur), texto) in enumerate(zip(plantilla, textos)):
        campos: dict[str, Any] = {
            "posicion": pos,
            "tipo": tipo,
            "duracion_s": dur,
            "texto_es": texto,
        }
        if tipo == "re_hook" and texto:
            campos["re_hook_texto"] = _recortar(texto, REHOOK_TEXTO_MAX_CHARS)
        bloques.append(BloqueGuion(**campos))

    total_real = sum(b.duracion_s for b in bloques)
    if abs(total_real - objetivo) > DURACION_TOLERANCIA_S:
        raise SupervisorError(
            "ERR_ORDER_BLOCKS",
            f"Duración total {total_real} s fuera de ±{DURACION_TOLERANCIA_S} s de {objetivo} s",
        )

    try:
        _validar_rehooks(bloques, objetivo)
    except ValueError as exc:
        raise SupervisorError("ERR_ORDER_BLOCKS", str(exc)) from exc

    return bloques
