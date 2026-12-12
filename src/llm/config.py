"""
llm/config.py -- Carga .env y expone toda la configuración del módulo LLM.
Nada más importa directamente de os.environ; todo pasa por aquí.
"""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Carga .env desde la raíz del proyecto (dos niveles arriba de src/llm/)
_ENV_PATH = Path(__file__).parent.parent.parent / ".env"
load_dotenv(_ENV_PATH)

# ---------------------------------------------------------------------------
# Keys de proveedores
# ---------------------------------------------------------------------------
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen3:4b")

# ---------------------------------------------------------------------------
# Modelos por proveedor
# ---------------------------------------------------------------------------
# Groq: qwen/qwen3.8-27b es el modelo disponible en esta cuenta.
# Gemini: gemini-3.5-flash-lite está disponible en la API actual.
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ---------------------------------------------------------------------------
# Timeouts (segundos)
# ---------------------------------------------------------------------------
TIMEOUT_GROQ_S: int = 45
TIMEOUT_GEMINI_S: int = 45
TIMEOUT_OLLAMA_S: int = 60       # 60s max; si no responde, cae a plantilla
GEMINI_IMAGE_TIMEOUT_S: int = 120

# ---------------------------------------------------------------------------
# Modelos de imágenes (Nano Banana) y directorio de salida
# ---------------------------------------------------------------------------
GEMINI_IMAGE_MODEL: str = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")
GEMINI_IMAGE_MODEL_FALLBACK: str = "gemini-3.1-flash-lite-image"
GEMINI_IMAGE_MODEL_PORTADA: str = "gemini-3-pro-image"
IMAGENES_DIR: Path = Path(__file__).parent.parent.parent / "data" / "imagenes"
# Imágenes por API (Nano Banana) desactivadas por defecto: el usuario genera
# la imagen con su propia herramienta y la sube/pega en la interfaz.
IMAGENES_API_HABILITADAS: bool = os.getenv("IMAGENES_API_HABILITADAS", "0").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)

# ---------------------------------------------------------------------------
# Reintentos y circuit breaker
# ---------------------------------------------------------------------------
MAX_RETRIES_PER_PROVIDER: int = 2       # intentos antes de pasar al siguiente
CIRCUIT_BREAKER_TTL_S: int = 3600       # 1h: tiempo que el breaker permanece abierto

# ---------------------------------------------------------------------------
# Cadenas de fallback por paso
# ---------------------------------------------------------------------------
# Orden: proveedor primario -> fallback 1 -> fallback final (Ollama siempre último)
CHAINS: dict[str, list[str]] = {
    "historia":        ["gemini", "ollama"],  # Groq excluido: output de 3 versiones supera 950 tok
    "desglose":        ["gemini", "ollama"],   # Groq excluido: JSON completo supera 950 tok
    "personajes":      ["gemini", "ollama"],   # Groq excluido: JSON con fichas supera 950 tok
    "titulos":         ["groq",   "gemini", "ollama"],
    "revisar_desglose":["gemini", "ollama"],         # Groq excluido: output puede superar 950 tokens
    "enriquecer_escenarios": ["gemini", "ollama"],   # Groq excluido: output supera 950 tok
    "enriquecer_animacion":  ["gemini", "ollama"],   # Groq excluido: output supera 950 tok
    "veo_clips":             ["gemini", "groq", "ollama"],  # clips cortos: Groq cabe bien aquí
    "chat_asistente":        ["gemini", "groq", "ollama"],  # respuestas cortas: todos caben
}

# ---------------------------------------------------------------------------
# Límites por minuto (token bucket) -- verificar en consola de cada proveedor
# ---------------------------------------------------------------------------
# Groq qwen/qwen3.8-27b: ~1,000 output tokens/min en tier gratuito (on_demand)
# Gemini Flash 2.0: 1,000,000 tokens/min en tier gratuito (límite real: req/min)
RATE_LIMITS: dict[str, dict[str, int]] = {
    "groq":   {"tokens_per_min": 1_000,       "requests_per_min": 30},
    "gemini": {"tokens_per_min": 1_000_000,   "requests_per_min": 15},
    "ollama": {"tokens_per_min": 999_999,     "requests_per_min": 999},
}

# ---------------------------------------------------------------------------
# Contexto reducido para Ollama (num_ctx)
# ---------------------------------------------------------------------------
OLLAMA_NUM_CTX: int = 4096       # ajusta según RAM libre; 2048 si hay <2GB
OLLAMA_KEEP_ALIVE_S: int = 60    # libera VRAM rápido tras el paso

# ---------------------------------------------------------------------------
# Telemetría
# ---------------------------------------------------------------------------
TELEMETRY_PATH: Path = Path(__file__).parent.parent.parent / "logs" / "llm_telemetry.jsonl"
