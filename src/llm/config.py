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
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
COHERE_API_KEY: str = os.getenv("COHERE_API_KEY", "")
DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")  # Fase 7: Nuevo provider
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen3:4b")

# ---------------------------------------------------------------------------
# Modelos por proveedor
# ---------------------------------------------------------------------------
# Groq: openai/gpt-oss-120b es el modelo de producción (qwen3.8-27b es Preview).
# Gemini: gemini-3.5-flash-lite está disponible en la API actual.
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Modelo Gemini opcional para pasos creativos (ej. gemini-2.5-flash / gemini-3-flash).
# Si no se define en .env, hereda GEMINI_MODEL.
GEMINI_MODEL_CREATIVE: str = os.getenv("GEMINI_MODEL_CREATIVE", "") or GEMINI_MODEL
# Respaldo automático dentro de Gemini si el modelo principal devuelve 503/ServerError.
# Gemini 2.0 Flash para vision multimodal (enriquecimiento visual)
GEMINI_MODEL_VISION: str = os.getenv("GEMINI_MODEL_VISION", "gemini-2.0-flash-exp")
GEMINI_MODEL_FALLBACK: str = os.getenv("GEMINI_MODEL_FALLBACK", "gemini-3.5-flash")
OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "openrouter/free")
COHERE_MODEL: str = os.getenv("COHERE_MODEL", "command-a-03-2025")

GEMINI_MODEL_BY_STEP: dict[str, str] = {
    "historia":              GEMINI_MODEL_CREATIVE,
    "desglose":              GEMINI_MODEL_CREATIVE,
    "personajes":            GEMINI_MODEL_CREATIVE,
    "veo_clips":             GEMINI_MODEL_CREATIVE,
    "titulos":               GEMINI_MODEL_CREATIVE,
    "enriquecer_escenarios": GEMINI_MODEL_CREATIVE,
    "enriquecer_animacion":  GEMINI_MODEL_CREATIVE,
    "enriquecimiento_visual": os.getenv("GEMINI_MODEL_VISION", "gemini-2.0-flash-exp"),
}

# gpt-oss razona: con esfuerzo alto gasta tokens de salida antes de escribir el
# JSON. Esfuerzo bajo para todos los pasos estructurados.
GROQ_REASONING_EFFORT: str = os.getenv("GROQ_REASONING_EFFORT", "low")
# Tope de salida para Groq (antes 950 fijo). Sube/baja según tu plan real.
GROQ_MAX_OUTPUT_TOKENS: int = int(os.getenv("GROQ_MAX_OUTPUT_TOKENS", "4096"))
# json_schema estricto en Groq: apagado por defecto hasta verificar el soporte
# del modelo en producción; con False se usa json_object + schema en el prompt.
GROQ_USAR_JSON_SCHEMA: bool = os.getenv("GROQ_USAR_JSON_SCHEMA", "0").strip().lower() in (
    "1", "true", "yes", "on",
)
# Presupuesto total de un paso LLM (segundos) para no congelar Streamlit.
# 180s (3min) permite completar incluso con cold start y latencias altas en Railway Free.
# Si el primer proveedor agota su timeout (60-90s), el fallback aún tiene margen suficiente.
PASO_PRESUPUESTO_S: int = int(os.getenv("PASO_PRESUPUESTO_S", "180"))
# Ollama fuera de la cadena en la nube; pon 1 para usarlo en local.
OLLAMA_INCLUIR_EN_CADENA: bool = os.getenv("OLLAMA_INCLUIR_EN_CADENA", "0").strip().lower() in (
    "1", "true", "yes", "on",
)

# ---------------------------------------------------------------------------
# Timeouts (segundos)
# ---------------------------------------------------------------------------
# Timeouts aumentados para Railway Free tier con cold start y latencias altas
TIMEOUT_GROQ_S: int = 60       # Aumentado de 45s
TIMEOUT_GEMINI_S: int = 90     # Aumentado de 60s (Gemini suele ser más lento en Railway)
TIMEOUT_OPENROUTER_S: int = 60 # Aumentado de 45s
TIMEOUT_COHERE_S: int = 60     # Aumentado de 45s
TIMEOUT_DEEPSEEK_S: int = 90   # Aumentado de 60s (DeepSeek puede ser lento con JSONs grandes)
TIMEOUT_OLLAMA_S: int = 60     # Sin cambios (local)
GEMINI_IMAGE_TIMEOUT_S: int = 150  # Aumentado de 120s para enriquecimiento visual

# Dict para que el orquestador consulte el timeout de cada proveedor por nombre.
PROVIDER_TIMEOUT_S: dict[str, int] = {
    "gemini":     TIMEOUT_GEMINI_S,
    "groq":       TIMEOUT_GROQ_S,
    "openrouter": TIMEOUT_OPENROUTER_S,
    "cohere":     TIMEOUT_COHERE_S,
    "deepseek":   TIMEOUT_DEEPSEEK_S,  # Fase 7
    "ollama":     TIMEOUT_OLLAMA_S,
}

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
# Tiempo mínimo restante en el presupuesto para que valga la pena intentar un
# proveedor. Si queda menos, se salta directamente al siguiente.
# Reducido a 15s para permitir intentos con proveedores más rápidos cuando queda poco tiempo.
PROVIDER_MIN_BUDGET_S: float = float(os.getenv("PROVIDER_MIN_BUDGET_S", "15"))

# ---------------------------------------------------------------------------
# Cadenas de fallback por paso
# ---------------------------------------------------------------------------
# Primario -> respaldo. Ollama sale por defecto (nube): se reengancha con
# OLLAMA_INCLUIR_EN_CADENA=1 para correr en local sin claves.
# Groq solo en pasos de salida corta: titulos, chat, revisión por parches y clips.
def construir_cadenas(incluir_ollama: bool | None = None) -> dict[str, list[str]]:
    """Construye cadenas de fallback con providers gratuitos.
    
    Fase 7: DeepSeek reemplaza a Groq (500K TPM vs 6K TPM).
    OpenRouter eliminado (no gratuito).
    
    NOTA: Para desglose en Railway Free tier, Gemini va primero porque DeepSeek
    puede tardar >60s. DeepSeek queda como fallback para precisión si Gemini falla.
    """
    base: dict[str, list[str]] = {
        "historia":                ["gemini", "cohere", "deepseek"],
        "desglose":                ["gemini", "deepseek", "cohere", "groq"],  # Groq último fallback
        "personajes":              ["cohere", "deepseek", "gemini"],
        "titulos":                 ["gemini", "deepseek", "cohere"],
        "revisar_desglose":        ["gemini", "deepseek", "cohere"],
        "enriquecer_escenarios":   ["gemini", "cohere", "deepseek"],
        "enriquecer_animacion":    ["gemini", "cohere", "deepseek"],
        "enriquecimiento_visual":  ["gemini"],  # Solo Gemini Vision (multimodal)
        "veo_clips":               ["gemini", "cohere", "deepseek"],
        "chat_asistente":          ["gemini", "deepseek", "cohere"],
        "revisor":                 ["cohere", "deepseek", "gemini"],
        "sugerir_ideas":           ["gemini", "deepseek", "cohere"],
        "ficha_desde_idea":        ["gemini", "deepseek", "cohere"],
    }
    con_ollama = OLLAMA_INCLUIR_EN_CADENA if incluir_ollama is None else incluir_ollama
    if con_ollama:
        return {k: v + ["ollama"] for k, v in base.items()}
    return {k: list(v) for k, v in base.items()}


CHAINS: dict[str, list[str]] = construir_cadenas()

# ---------------------------------------------------------------------------
# Límites por minuto (token bucket) -- verificar en consola de cada proveedor
# ---------------------------------------------------------------------------
# Groq (plan gratuito): 6,000 tokens/min sumando entrada + salida, 30 req/min.
# Gemini: Google no publica cifras fijas; llegan por variables de entorno.
RATE_LIMITS: dict[str, dict[str, int]] = {
    "gemini": {
        "tokens_per_min":   int(os.getenv("GEMINI_TOKENS_PER_MIN", "1000000")),
        "requests_per_min": int(os.getenv("GEMINI_REQUESTS_PER_MIN", "15")),
    },
    "groq": {
        "tokens_per_min":   int(os.getenv("GROQ_TOKENS_PER_MIN", "6000")),
        "requests_per_min": int(os.getenv("GROQ_REQUESTS_PER_MIN", "30")),
    },
    "deepseek": {  # Fase 7: 83x más que Groq (500K vs 6K TPM)
        "tokens_per_min":   int(os.getenv("DEEPSEEK_TOKENS_PER_MIN", "500000")),
        "requests_per_min": int(os.getenv("DEEPSEEK_REQUESTS_PER_MIN", "50")),
    },
    "cohere": {
        "tokens_per_min":   int(os.getenv("COHERE_TOKENS_PER_MIN", "1000000")),
        "requests_per_min": int(os.getenv("COHERE_REQUESTS_PER_MIN", "10000")),
    },
    "ollama": {"tokens_per_min": 0, "requests_per_min": 0},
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

# ---------------------------------------------------------------------------
# Feature flags (Fase de consolidación)
# ---------------------------------------------------------------------------
USE_LEGACY_METRICS_FORMAT = os.getenv("USE_LEGACY_METRICS_FORMAT", "1").strip() in ("1", "true", "yes")
# Default: 1 (habilitado) por backward compatibility
# Cambiar a 0 cuando todos los consumers usen formato inglés
