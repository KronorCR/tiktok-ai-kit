"""
ollama_client.py -- Cliente Ollama con reintentos, format, compactación y tope de tokens.

Responsabilidades:
- Llamar a ollama.chat con reintentos (MAX_RETRIES) y timeout (OLLAMA_TIMEOUT_S).
- Aplicar `format` (JSON schema) cuando se le pida y validar la respuesta con Pydantic.
- Detectar ERR_TRUNCATED y compactar el prompt según el orden de §3.5 de v10.
- Lanzar SupervisorError con el código ERR_* correcto en cada fallo.

No contiene lógica de negocio (eso está en prompt_orchestrator.py).
"""

from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any, Optional, Type

try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]
from pydantic import BaseModel, ValidationError

import config as cfg
from supervisor import SupervisorError

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
_LOCK = threading.Lock()   # solo una llamada a la vez (evita swap en hardware limitado)

# ---------------------------------------------------------------------------
# Detección de disponibilidad de Ollama
# ---------------------------------------------------------------------------
_ollama_disponible: Optional[bool] = None   # None = no comprobado aún
_ollama_ultima_comprobacion: float = 0.0
_OLLAMA_CHECK_TTL_S: float = 30.0           # re-comprobar cada 30s


def is_available(timeout_s: float = 2.0) -> bool:
    """
    Devuelve True si Ollama está corriendo y responde en `timeout_s` segundos.
    El resultado se cachea 30s para no hacer ping en cada llamada.
    """
    global _ollama_disponible, _ollama_ultima_comprobacion
    ahora = time.monotonic()
    if (_ollama_disponible is not None
            and ahora - _ollama_ultima_comprobacion < _OLLAMA_CHECK_TTL_S):
        return _ollama_disponible

    resultado: list[bool] = [False]

    def _ping():
        try:
            # list() es el endpoint más ligero de la API de Ollama
            ollama.list()
            resultado[0] = True
        except Exception:
            resultado[0] = False

    t = threading.Thread(target=_ping, daemon=True)
    t.start()
    t.join(timeout=timeout_s)
    # Si el hilo sigue corriendo tras el timeout, Ollama no respondió
    disponible = resultado[0] if not t.is_alive() else False
    _ollama_disponible = disponible
    _ollama_ultima_comprobacion = ahora
    if not disponible:
        log.info("Ollama no disponible (timeout=%.1fs) -- pasos Ollama se omitirán", timeout_s)
    return disponible


def reset_disponibilidad() -> None:
    """Fuerza re-comprobación en la próxima llamada a is_available(). Útil en tests."""
    global _ollama_disponible
    _ollama_disponible = None


# ---------------------------------------------------------------------------
# Detección de truncamiento
# ---------------------------------------------------------------------------

def _fue_truncado(resp: Any) -> bool:
    """True si Ollama cortó la respuesta por contexto (done_reason='length')."""
    if isinstance(resp, dict):
        return resp.get("done_reason") == "length"
    return getattr(resp, "done_reason", None) == "length"


def _extraer_texto(resp: Any) -> str:
    """Extrae el texto de la respuesta de ollama.chat (dict u objeto)."""
    try:
        if isinstance(resp, dict):
            return resp["message"]["content"] or ""
        return resp.message.content or ""
    except (KeyError, AttributeError, TypeError):
        return ""


def _extraer_metricas(resp: Any) -> dict[str, int]:
    """prompt_eval_count, eval_count, eval_duration, etc."""
    campos = ("prompt_eval_count", "eval_count", "eval_duration",
              "prompt_eval_duration", "load_duration")
    out: dict[str, int] = {}
    for c in campos:
        v = resp.get(c) if isinstance(resp, dict) else getattr(resp, c, None)
        if v is not None:
            out[c] = int(v)
    return out


# ---------------------------------------------------------------------------
# Compactación de prompt (§3.5 de v10)
# Orden de recorte: RAG context → ejemplos → descripción de personajes →
#                   historial de bloques → instrucciones opcionales
# Se aplica cuando la llamada devuelve ERR_TRUNCATED.
# ---------------------------------------------------------------------------

def _compactar(mensajes: list[dict], nivel: int) -> list[dict]:
    """
    Recorta el prompt de forma progresiva. Cada nivel elimina una capa más.

    Nivel 1: elimina mensajes con role='system' que contengan la etiqueta [RAG]
    Nivel 2: elimina mensajes con role='system' que contengan la etiqueta [EJEMPLOS]
    Nivel 3: trunca a la mitad los mensajes con role='system' que contengan [PERSONAJES]
    Nivel 4: elimina todo excepto el primer mensaje de sistema y el último de usuario

    Devuelve la lista modificada (copia).
    """
    msgs = [dict(m) for m in mensajes]
    if nivel == 1:
        return [m for m in msgs if not ("[RAG]" in m.get("content", "")
                                        and m.get("role") == "system")]
    if nivel == 2:
        return [m for m in msgs if not ("[EJEMPLOS]" in m.get("content", "")
                                        and m.get("role") == "system")]
    if nivel == 3:
        result = []
        for m in msgs:
            if "[PERSONAJES]" in m.get("content", "") and m.get("role") == "system":
                mid = len(m["content"]) // 2
                result.append({**m, "content": m["content"][:mid] + "\n[...compactado...]"})
            else:
                result.append(m)
        return result
    # nivel >= 4: modo mínimo
    sistemas = [m for m in msgs if m.get("role") == "system"]
    usuarios = [m for m in msgs if m.get("role") == "user"]
    minimo = []
    if sistemas:
        minimo.append(sistemas[0])
    if usuarios:
        minimo.append(usuarios[-1])
    return minimo


# ---------------------------------------------------------------------------
# Llamada principal
# ---------------------------------------------------------------------------

def llamar(
    mensajes: list[dict],
    *,
    model: str | None = None,
    schema: Optional[dict] = None,
    pydantic_model: Optional[Type[BaseModel]] = None,
    etiqueta: str = "",
    max_retries: int | None = None,
) -> tuple[str, dict[str, int]]:
    """
    Llama a Ollama con reintentos y compactación automática.

    Parámetros
    ----------
    mensajes      : lista de dicts {role, content}.
    model         : modelo Ollama; por defecto cfg.MODEL_MAIN.
    schema        : JSON schema para `format`; None = texto libre.
    pydantic_model: si se indica, valida el texto como JSON contra este modelo.
    etiqueta      : nombre de la etapa (para logs y errores).
    max_retries   : número máximo de reintentos; por defecto cfg.MAX_RETRIES.

    Retorna
    -------
    (texto, metricas) donde texto es el contenido de la respuesta y
    metricas es el dict de contadores de Ollama.

    Lanza
    -----
    SupervisorError con código ERR_* apropiado.
    """
    modelo = model or cfg.MODEL_MAIN
    n_retries = max_retries if max_retries is not None else cfg.MAX_RETRIES
    msgs = [dict(m) for m in mensajes]
    nivel_compact = 0
    ultimo_error: Exception | None = None

    # Verificar disponibilidad antes de intentar -- falla rápido si Ollama está caído
    if not is_available():
        raise SupervisorError(
            "ERR_OLLAMA_UNREACHABLE",
            f"{etiqueta}: Ollama no está disponible en este entorno.",
        )

    for intento in range(1, n_retries + 1):
        kwargs: dict[str, Any] = {
            "model": modelo,
            "messages": msgs,
            "options": {"temperature": 0.0},
            "keep_alive": cfg.KEEPALIVE_S,
        }
        if schema is not None:
            kwargs["format"] = schema

        try:
            with _LOCK:
                resp = _chat_con_timeout(kwargs)
        except SupervisorError as exc:
            # ERR_OLLAMA_UNREACHABLE y ERR_TIMEOUT_CALL son reintentables
            if exc.code in ("ERR_OLLAMA_UNREACHABLE",):
                ultimo_error = exc
                log.warning("[%s] intento %d/%d SupervisorError reintentable: %s",
                            etiqueta, intento, n_retries, exc.code)
                if intento < n_retries:
                    time.sleep(1.5 * intento)
                continue
            raise
        except Exception as exc:
            ultimo_error = exc
            log.warning("[%s] intento %d/%d falló: %s", etiqueta, intento, n_retries, exc)
            if intento < n_retries:
                time.sleep(1.5 * intento)
            continue

        texto = _extraer_texto(resp)
        metricas = _extraer_metricas(resp)

        # Truncamiento: compactar y reintentar
        if _fue_truncado(resp):
            nivel_compact += 1
            if nivel_compact <= 4:
                log.warning("[%s] truncado (nivel compact %d)", etiqueta, nivel_compact)
                msgs = _compactar(msgs, nivel_compact)
                # Registra en metricas que hubo truncamiento
                metricas["_truncado"] = nivel_compact
                continue
            raise SupervisorError(
                "ERR_PROMPT_OVERFLOW",
                f"{etiqueta}: prompt demasiado largo tras {nivel_compact} niveles de compactación",
            )

        # Validación Pydantic opcional
        if pydantic_model is not None:
            try:
                pydantic_model.model_validate_json(texto)
            except (ValidationError, ValueError) as exc:
                ultimo_error = exc
                log.warning("[%s] intento %d JSON inválido: %s", etiqueta, intento, exc)
                if intento < n_retries:
                    time.sleep(1.0)
                continue

        return texto, metricas

    # Agotamos reintentos
    code = "ERR_JSON_SCHEMA" if (pydantic_model and isinstance(ultimo_error, (ValidationError, ValueError))) else "ERR_MAX_RETRIES"
    raise SupervisorError(
        code,
        f"{etiqueta}: {n_retries} reintentos agotados. Último error: {ultimo_error}",
    )


# ---------------------------------------------------------------------------
# Timeout via thread
# ---------------------------------------------------------------------------

def _chat_con_timeout(kwargs: dict) -> Any:
    """
    Ejecuta ollama.chat en un hilo con timeout OLLAMA_TIMEOUT_S.
    Lanza SupervisorError("ERR_TIMEOUT_CALL") si excede el tiempo.
    Lanza SupervisorError("ERR_OLLAMA_UNREACHABLE") si Ollama no responde.
    """
    resultado: list[Any] = [None]
    excepcion: list[Exception | None] = [None]

    def _run():
        try:
            resultado[0] = ollama.chat(**kwargs)
        except Exception as exc:
            excepcion[0] = exc

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout=cfg.OLLAMA_TIMEOUT_S)

    if t.is_alive():
        raise SupervisorError(
            "ERR_TIMEOUT_CALL",
            f"ollama.chat tardó más de {cfg.OLLAMA_TIMEOUT_S}s",
        )

    if excepcion[0] is not None:
        exc = excepcion[0]
        if getattr(exc, "status_code", None) == 404:
            raise SupervisorError(
                "ERR_MODEL_NOT_FOUND",
                str(exc),
            )
        raise SupervisorError(
            "ERR_OLLAMA_UNREACHABLE",
            str(exc),
        )

    return resultado[0]
