"""
llm/providers/base.py -- Interfaz que todo proveedor debe implementar.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from src.llm.types import LLMRequest, LLMResponse


class BaseProvider(ABC):
    name: str = "base"

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Envía la petición al proveedor y devuelve una LLMResponse normalizada.
        Traduce cualquier excepción HTTP al error tipado correspondiente
        (RateLimitError, QuotaExhaustedError, TimeoutError, AuthError, ServerError).
        """
        ...

    def is_available(self) -> bool:
        """True si el proveedor tiene key configurada y puede recibir peticiones."""
        return True
