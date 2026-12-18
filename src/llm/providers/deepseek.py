"""Provider DeepSeek para el orquestador LLM.

DeepSeek ofrece modelos de alta calidad comparables a GPT-4 de forma gratuita:
- deepseek-chat: Conversacional de propósito general
- deepseek-coder: Especializado en código

Límites gratuitos:
- 50 requests por minuto
- 500,000 tokens por minuto
- Latencia: ~16-20s promedio

Documentación: https://platform.deepseek.com/api-docs
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

import requests

from src.llm.providers.base import BaseProvider
from src.llm.types import (
    AuthError, InvalidOutputError, LLMRequest, LLMResponse,
    QuotaExhaustedError, RateLimitError, ServerError, TimeoutError
)

logger = logging.getLogger(__name__)

MODEL = "deepseek-chat"
TIMEOUT_S = 60


class DeepSeekProvider(BaseProvider):
    """Provider para DeepSeek API."""
    
    name = "deepseek"
    
    def is_available(self) -> bool:
        """Verifica si DeepSeek está disponible (API key configurada)."""
        from llm import config
        return bool(config.DEEPSEEK_API_KEY)
    
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Genera contenido con DeepSeek.
        
        Args:
            request: Petición normalizada con system prompt y usuario.
            
        Returns:
            LLMResponse con provider="deepseek".
            
        Raises:
            AuthError: Si la API key es inválida.
            QuotaExhaustedError: Si se agotó la cuota.
            RateLimitError: Si se excede el rate limit.
            TimeoutError: Si la llamada excede TIMEOUT_S.
            ServerError: Si DeepSeek devuelve 5xx.
            InvalidOutputError: Si la respuesta no es JSON válido.
        """
        from llm import config
        
        if not config.DEEPSEEK_API_KEY:
            raise AuthError("DEEPSEEK_API_KEY no configurada")
        
        headers = {
            "Authorization": f"Bearer {config.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = [
            {"role": "system", "content": request.system},
            {"role": "user", "content": request.prompt}
        ]
        
        payload: dict[str, Any] = {
            "model": MODEL,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
        }
        
        # DeepSeek soporta JSON schema (OpenAI-compatible)
        if request.json_schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": f"{request.step_name}_schema",
                    "strict": True,
                    "schema": request.json_schema
                }
            }
        
        logger.info(f"Llamando a DeepSeek ({MODEL}) para paso '{request.step_name}'")
        
        t0 = time.monotonic()
        
        try:
            response = requests.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=TIMEOUT_S
            )
            
            latency_ms = int((time.monotonic() - t0) * 1000)
            
            # Manejar errores HTTP
            if response.status_code == 401:
                raise AuthError("API key inválida")
            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", "60"))
                raise RateLimitError(retry_after_s=retry_after)
            elif response.status_code == 402:
                raise QuotaExhaustedError("Cuota agotada")
            elif 500 <= response.status_code < 600:
                raise ServerError(f"DeepSeek devolvió {response.status_code}")
            
            response.raise_for_status()
            
        except requests.Timeout as e:
            logger.warning(f"DeepSeek timeout después de {TIMEOUT_S}s: {e}")
            raise TimeoutError(f"DeepSeek excedió {TIMEOUT_S}s") from e
            
        except requests.RequestException as e:
            logger.error(f"Error HTTP en DeepSeek: {e}")
            raise InvalidOutputError(
                errors=[f"Error de red: {e}"],
                retryable=True
            ) from e
        
        data = response.json()
        
        # Extraer texto de la respuesta
        choice = data.get("choices", [{}])[0]
        message = choice.get("message", {})
        text = message.get("content", "")
        
        if not text:
            raise InvalidOutputError(
                errors=["DeepSeek devolvió respuesta vacía"],
                retryable=True
            )
        
        # Parsear JSON
        parsed_json: dict[str, Any] | None = None
        try:
            parsed_json = json.loads(text)
        except json.JSONDecodeError as e:
            logger.warning(f"DeepSeek no devolvió JSON válido: {e}")
            # Si pidió JSON schema, es error; si no, puede ser texto plano aceptable
            if request.json_schema:
                raise InvalidOutputError(
                    errors=[f"JSON inválido: {e}"],
                    retryable=True
                ) from e
        
        # Extraer métricas de uso
        usage = data.get("usage", {})
        tokens_in = usage.get("prompt_tokens", 0)
        tokens_out = usage.get("completion_tokens", 0)
        
        return LLMResponse(
            text=text,
            parsed_json=parsed_json,
            provider="deepseek",
            model=MODEL,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
        )

