"""
config.py -- Fuente única de constantes del proyecto.
Todos los módulos importan desde aquí; NUNCA escriben números mágicos.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Rutas base
# ROOT se resuelve dinámicamente para funcionar en Linux (Railway) y Windows local.
# En Railway: directorio padre de src/ (es decir /app).
# En Windows local: sigue apuntando a C:\ProyectoTikTok si TIKTOK_ROOT no está definida.
# ---------------------------------------------------------------------------
ROOT = Path(os.getenv("TIKTOK_ROOT", str(Path(__file__).resolve().parent.parent)))
DATA_DIR        = ROOT / "data"
DB_PATH         = DATA_DIR / "db" / "viral.db"
DB_BACKUP_DIR   = DATA_DIR / "db" / "backups"
CHROMA_DIR      = DATA_DIR / "db" / "chroma"        # reservado (no usado en v1.0)
INPUT_VIDEOS    = DATA_DIR / "input_videos"
GUIONES_DIR     = DATA_DIR / "guiones_virales"
TEMPLATES_DIR   = ROOT / "src" / "templates"
LOGS_DIR        = ROOT / "logs"
CHECKPOINT_DIR  = ROOT / "data" / "checkpoints"

# ---------------------------------------------------------------------------
# Modelos Ollama
# ---------------------------------------------------------------------------
MODEL_MAIN      = "qwen3:4b"          # L2, L3a, L3b, L6, L7a, L7b
MODEL_VL        = "qwen2.5vl:3b"      # L1 (visión), L5 (QA visual)
MODEL_EMBED     = "bge-m3"            # embeddings anti-clonación y RAG

# ---------------------------------------------------------------------------
# Tokens por etapa (§3.4 de v10)
# ---------------------------------------------------------------------------
# Kit 60 s
KIT_60S_MIN     = 8_200
KIT_60S_MAX     = 8_650
# Kit 120 s
KIT_120S_MIN    = 12_300
KIT_120S_MAX    = 12_750
# Kit 120 s degradado (B1)
KIT_120S_DEG_MIN = 10_050
KIT_120S_DEG_MAX = 10_500
# Kit 60 s degradado
KIT_60S_DEG_MIN  = 6_750
KIT_60S_DEG_MAX  = 7_200

# ---------------------------------------------------------------------------
# Visión (§3.4.1)
# ---------------------------------------------------------------------------
MAX_PIXELS          = 400_000       # px por frame antes de enviar al VLM
FRAME_TOK_MIN       = 390           # tokens/frame a 400k px  (400k/1024)
FRAME_TOK_MAX       = 510           # cota superior práctica
FRAMES_PER_PLAN_A   = 60
FRAMES_PER_PLAN_B1  = 30
VISION_BATCH_MAX    = 2_400         # tokens por lote (4 frames × 600 ≈ 2 400)
VISION_BATCH_SIZE   = 4             # frames por lote

# Prefill visión (minutos)
PREFILL_A_MIN    = 8.0
PREFILL_A_MAX    = 10.0
PREFILL_B1_MIN   = 3.2
PREFILL_B1_MAX   = 4.2

# ---------------------------------------------------------------------------
# Tiempos end-to-end (minutos, §3.4.4)
# ---------------------------------------------------------------------------
E2E_A_MIN        = 50.5
E2E_A_MAX        = 58.0
E2E_B1_MIN       = 39.0
E2E_B1_MAX       = 46.0

# ---------------------------------------------------------------------------
# Presupuesto de máquina y tope global (§7.3)
# ---------------------------------------------------------------------------
MACHINE_BUDGET_60S_MIN  = 16   # minutos
MACHINE_BUDGET_60S_MAX  = 18
MACHINE_BUDGET_120S_A_MIN  = E2E_A_MIN
MACHINE_BUDGET_120S_A_MAX  = E2E_A_MAX
MACHINE_BUDGET_120S_B1_MIN = E2E_B1_MIN
MACHINE_BUDGET_120S_B1_MAX = E2E_B1_MAX

GLOBAL_TIMEOUT_FACTOR   = 1.5   # tope = 1.5 × presupuesto medido en P0-A
GLOBAL_TIMEOUT_120S_PROVISIONAL = 75  # min (Plan A) hasta que P0-A lo calibre
GLOBAL_TIMEOUT_60S_PROVISIONAL  = 25  # min

# ---------------------------------------------------------------------------
# Re-hooks (§5.1 de v10)
# ---------------------------------------------------------------------------
REHOOK_DENSITY          = 1 / 30    # >= 1 re-hook por cada 30 s
REHOOK_FIRST_MAX_S      = 40        # primer re-hook en <= 40 s
REHOOK_LAST_TO_END_MAX_S = 40       # último re-hook a <= 40 s del final (corregido v10)
REHOOK_MIN_GAP_S        = 12        # separación mínima entre re-hooks
REHOOK_MAX_GAP_S        = 35        # separación máxima
REHOOK_ALIGN_TOL_S      = 2         # tolerancia de alineación con bloque re_hook
REHOOK_BLOCK_DURATIONS  = (4, 6, 8) # duraciones permitidas de bloque re_hook (s)
HOOK_BLOCK_DURATION_S   = 4         # el bloque hook SIEMPRE es 4 s

# ---------------------------------------------------------------------------
# Duración objetivo (s)
# ---------------------------------------------------------------------------
DURACION_OBJETIVO_DEFAULT_S = 72
DURACION_MIN_S = 45
DURACION_MAX_S = 120

# ---------------------------------------------------------------------------
# Reintentos y timeouts de llamadas a Ollama
# ---------------------------------------------------------------------------
MAX_RETRIES         = 3
OLLAMA_TIMEOUT_S    = 600       # 10 min por llamada -- qwen3:4b razona ~3-5 min sin think=False
KEEPALIVE_S         = 300       # 5 min de keepalive
NO_THINK_PREFIX     = ""  # desactivado; se usa think=False en ollama_client

# ---------------------------------------------------------------------------
# RAG
# ---------------------------------------------------------------------------
RAG_TOP_K           = 3
RAG_SIM_THRESHOLD   = 0.72      # coseno; calibrar en Fase 2
RAG_FRESHNESS_DAYS  = 90        # peso extra a guiones < 90 días

# ---------------------------------------------------------------------------
# Anti-clonación (§5.5)
# ---------------------------------------------------------------------------
JACCARD_NGRAM       = 5         # n-gramas de palabras
JACCARD_THRESHOLD   = 0.35      # > 0.35 => sospechoso
COSINE_THRESHOLD    = 0.90      # > 0.90 => clonar, rechazar (calibrar en Fase 2)

# ---------------------------------------------------------------------------
# QA visual (§8.1)
# ---------------------------------------------------------------------------
QA_WILSON_MAX_FP    = 0.20      # límite superior IC Wilson 95% de falsos aprobados
QA_N_MIN            = 40        # mínimo de imágenes etiquetadas
QA_N_OPT            = 100       # óptimo para IC estrecho

# ---------------------------------------------------------------------------
# Tesis (§5.4)
# ---------------------------------------------------------------------------
TESIS_SIM_THRESHOLD = 0.70      # hipótesis; calibrar en Fase 3
TESIS_WEAK_PERCENTILE = 20      # percentil por debajo del cual un bloque es "débil"
TESIS_EXCLUDE_TYPES = {"hook", "cta", "re_hook"}  # excluir de evaluación de debilidad

# ---------------------------------------------------------------------------
# Tokens de prompt (L3a peor caso, §5.3)
# ---------------------------------------------------------------------------
L3A_WORST_CASE_TOKENS = 1_100

# ---------------------------------------------------------------------------
# Transcripción (§4.1)
# ---------------------------------------------------------------------------
WHISPER_MODEL_SIZE  = "base"    # faster-whisper model size
WHISPER_FACTOR      = 0.012     # s de audio / token de transcripción (heurística)
WHISPER_VAD_FILTER  = True

# ---------------------------------------------------------------------------
# Vídeo / preproceso
# ---------------------------------------------------------------------------
OUTPUT_FPS          = 30        # CFR objetivo
OUTPUT_RESOLUTION   = "1080p"   # Plan A/B1; "720p" si Plan B2
ASPECT_RATIO        = "9:16"
CODEC_ALLOWLIST     = ("h264", "hevc", "vp9", "av1")
MAX_VIDEO_DURATION_S = 180      # vídeos > 3 min se rechazan

# ---------------------------------------------------------------------------
# Flow / imágenes
# ---------------------------------------------------------------------------
FLOW_RESOLUTION     = "1080x1920"
FLOW_DURATIONS      = (4, 6, 8)   # s; verificar en P0-B
FLOW_MIN_DURATION   = 4

# ---------------------------------------------------------------------------
# Esfuerzo estimado (h, §9 de v10)
# ---------------------------------------------------------------------------
ESFUERZO_MIN_H  = 68
ESFUERZO_MAX_H  = 93

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_MAX_BYTES   = 10 * 1024 * 1024   # 10 MB por fichero de log
LOG_BACKUP_COUNT = 5
