"""
llm/types.py -- Contratos comunes del módulo de orquestación LLM.
Todos los proveedores y el orquestador hablan en estos tipos.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------

@dataclass
class LLMRequest:
    """Petición normalizada que recibe cualquier Provider."""
    system: str
    prompt: str
    step_name: str                        # "historia" | "desglose" | "personajes" | "titulos" | "enriquecimiento_visual"
    json_schema: Optional[dict[str, Any]] = None   # JSON Schema para structured output
    temperature: float = 0.4
    max_output_tokens: int = 2048
    model_override: Optional[str] = None
    image_paths: Optional[list[str]] = None          # Paths to image files for multimodal
    image_detail: str = "auto"                       # "auto" | "low" | "high" (Gemini Vision)


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------

@dataclass
class LLMResponse:
    """Respuesta normalizada que devuelve cualquier Provider."""
    text: str
    parsed_json: Optional[Any]            # None si json_schema es None o el parse falló
    provider: str                         # "groq" | "gemini" | "ollama"
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    attempts: int = 1
    degraded: bool = False                # True si llegó por Ollama o plantilla
    fallback_reason: Optional[str] = None # por qué se usó este proveedor


# ---------------------------------------------------------------------------
# Errores tipados
# ---------------------------------------------------------------------------

class LLMError(Exception):
    """Base de todos los errores del módulo."""
    provider: str = ""


class RateLimitError(LLMError):
    """429 -- demasiadas peticiones por minuto. Reintentable con espera."""
    def __init__(self, msg: str = "", retry_after_s: float = 2.0):
        super().__init__(msg)
        self.retry_after_s = retry_after_s


class QuotaExhaustedError(LLMError):
    """Límite diario agotado. No reintentar; abrir circuit breaker."""


class TimeoutError(LLMError):  # noqa: A001
    """La llamada superó el timeout configurado."""


class AuthError(LLMError):
    """Key inválida o sin permisos. No reintentar nunca."""


class ServerError(LLMError):
    """Error 5xx del proveedor. 1 reintento, luego siguiente."""


class InvalidOutputError(LLMError):
    """La salida no pasó la validación. Se reinyecta el error en el reintento."""
    def __init__(self, msg: str = "", errors: list[str] | None = None, retryable: bool = True):
        super().__init__(msg)
        self.errors: list[str] = errors or []
        self.retryable: bool = retryable  # False para errores HTTP 4xx (no tiene sentido reintentar)


class AllProvidersFailedError(LLMError):
    """Toda la cadena falló. La UI decide qué mostrar."""
    def __init__(self, step: str, reasons: list[str]):
        # Resumen compacto de los proveedores que fallaron (evita ocultar el fallo real tras "sin API key")
        resumen = " | ".join(str(r).splitlines()[0][:90] for r in reasons[:3]) if reasons else "sin detalle"
        super().__init__(
            f"No se pudo completar '{step}'. "
            f"Todos los proveedores fallaron: {resumen}"
        )
        self.step = step
        self.reasons = reasons

    @property
    def detalle_tecnico(self) -> str:
        """Lista completa de razones, para mostrar en un expander opcional."""
        return "\n".join(f"  [{i+1}] {r}" for i, r in enumerate(self.reasons))
