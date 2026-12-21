# 🎯 PLAN FASE 4 - Mejoras de Arquitectura y Testing

**Fecha:** 2024-12-21  
**Base:** Fases 1-3 completadas (Seguridad + Arquitectura básica + Validación)  
**Objetivo:** Mejorar observabilidad, reducir duplicación, fortalecer tests

---

## 📋 PROBLEMAS A RESOLVER

| ID | Problema | Prioridad | Esfuerzo | Impacto |
|----|----------|-----------|----------|---------|
| **A3** | Telemetría no estructurada | Alta | M (4-6h) | Debugging más rápido |
| **A5** | Código duplicado pipelines | Media | L (1-2 días) | Mantenibilidad |
| **A6** | Tests sin aislamiento | Alta | M (4-6h) | Confiabilidad CI/CD |
| **M4** | Código muerto en raíz | Baja | S (15 min) | Limpieza |

**Decisión:** Abordar **A3 (logging estructurado)** y **A6 (aislamiento tests)** en Fase 4.  
Dejar **A5 (duplicación pipelines)** para Fase 5 (refactor mayor).

---

## 🚀 FASE 4: OBSERVABILIDAD Y TESTING (5-7 horas)

### Parte 1: Logging Estructurado (A3) - 3 horas

#### Problema Actual
```python
# src/llm/orchestrator.py líneas 50-120
# Logging inconsistente, difícil de parsear
logger.info(f"Llamando provider {provider} con prompt...")
logger.error(f"Error: {str(e)}")

# src/api/routes/videos.py
# Mezclado de print() y logger.info()
print(f"[DEBUG] Request: {data}")
logger.info("Video generation started")
```

**Consecuencias:**
- Logs imposibles de filtrar en Railway
- No hay request_id consistente para tracing
- Métricas (latencia, errores) requieren parsing manual

#### Solución: Adoptar Logging Estructurado

**Opción elegida:** `structlog` (ya usado parcialmente en el proyecto)

**Paso 1.1: Verificar uso actual de structlog (10 min)**
```bash
# Buscar imports de structlog en el código
grep -r "import structlog" src/
grep -r "from structlog" src/
```

**Paso 1.2: Configurar structlog global (30 min)**
```python
# Archivo NUEVO: src/logging_config.py
"""
Configuración centralizada de logging estructurado.
Usar en app.py, app_v2.py, bot_telegram.py como primera línea.
"""
import logging
import sys
from typing import Any

import structlog
from structlog.types import EventDict, Processor


def add_app_context(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Agrega contexto de aplicación a cada log."""
    event_dict["app"] = "tiktok-ai-kit"
    event_dict["environment"] = "production"  # Leer de ENV
    return event_dict


def setup_logging(service_name: str, level: str = "INFO") -> None:
    """
    Configura logging estructurado para un servicio.
    
    Args:
        service_name: "api", "streamlit", "bot", "worker"
        level: "DEBUG", "INFO", "WARNING", "ERROR"
    """
    # Procesadores para desarrollo (con colores)
    dev_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_app_context,
        structlog.dev.ConsoleRenderer()
    ]
    
    # Procesadores para producción (JSON)
    prod_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_app_context,
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ]
    
    # Detectar entorno
    import os
    is_production = os.getenv("RAILWAY_ENVIRONMENT") is not None
    
    structlog.configure(
        processors=prod_processors if is_production else dev_processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(level)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configurar stdlib logging para redirigir a structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.getLevelName(level),
    )
    
    # Logger inicial
    logger = structlog.get_logger(service=service_name)
    logger.info("logging_configured", service=service_name, level=level)
    return logger


def get_logger(name: str) -> structlog.BoundLogger:
    """Obtiene logger estructurado para un módulo."""
    return structlog.get_logger(module=name)
```

**Paso 1.3: Integrar en servicios (45 min)**
```python
# Archivo: src/api/app.py (líneas 1-10)
from logging_config import setup_logging

# Primera línea después de imports
setup_logging("api", level="INFO")

# Reemplazar todos los logger.getLogger() por:
from logging_config import get_logger
logger = get_logger(__name__)

# Uso:
logger.info("video_generation_started", job_id=job_id, provider="gemini")
logger.error("provider_failed", provider="groq", error=str(e), retry_count=2)
```

```python
# Archivo: src/app_v2.py (línea 15)
from logging_config import setup_logging
setup_logging("streamlit", level="INFO")
```

```python
# Archivo: bot_telegram.py (línea 15)
from logging_config import setup_logging
setup_logging("bot", level="INFO")
```

**Paso 1.4: Migrar logging en orquestador LLM (60 min)**
```python
# Archivo: src/llm/orchestrator.py
from logging_config import get_logger

logger = get_logger(__name__)

# ANTES:
logger.info(f"Calling {provider} with model {model}")

# DESPUÉS:
logger.info(
    "llm_call_start",
    provider=provider,
    model=model,
    prompt_length=len(prompt),
    max_tokens=max_tokens
)

# ANTES:
logger.error(f"Provider {provider} failed: {str(e)}")

# DESPUÉS:
logger.error(
    "provider_failed",
    provider=provider,
    model=model,
    error_type=type(e).__name__,
    error_msg=str(e),
    retry_count=retry_count,
    exc_info=True  # Stack trace automático
)
```

**Paso 1.5: Agregar request tracing (30 min)**
```python
# Archivo: src/api/middleware/request_id.py (NUEVO)
"""
Middleware para agregar request_id único a cada petición.
"""
import uuid
from flask import Flask, g, request
import structlog


def setup_request_tracing(app: Flask) -> None:
    """Configura middleware de tracing."""
    
    @app.before_request
    def add_request_id():
        """Genera request_id único y lo agrega al contexto."""
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        g.request_id = request_id
        
        # Bind a contexto de structlog (disponible en todos los logs)
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.path,
            ip=request.remote_addr
        )
    
    @app.after_request
    def log_request(response):
        """Log de cada request con métricas."""
        logger = structlog.get_logger()
        logger.info(
            "request_completed",
            status_code=response.status_code,
            content_length=response.content_length
        )
        return response
```

```python
# Archivo: src/api/app.py (integración)
from middleware.request_id import setup_request_tracing

def create_app():
    app = Flask(__name__)
    setup_request_tracing(app)  # <-- Agregar después de crear app
    # ... resto de configuración
```

**Paso 1.6: Actualizar requirements.txt (5 min)**
```txt
# Verificar si structlog ya está, agregar versión explícita:
structlog==24.1.0
```

**Paso 1.7: Documentar uso (10 min)**
```markdown
# Archivo: docs/LOGGING.md (NUEVO)
# Logging Estructurado

## Configuración

Cada servicio debe llamar `setup_logging()` al inicio:

\`\`\`python
from logging_config import setup_logging
setup_logging("api", level="INFO")
\`\`\`

## Uso en módulos

\`\`\`python
from logging_config import get_logger

logger = get_logger(__name__)

# ✅ CORRECTO: Key-value pairs
logger.info("user_action", action="video_created", user_id=123, duration_s=45)

# ❌ INCORRECTO: f-strings
logger.info(f"User {user_id} created video")
\`\`\`

## Búsqueda en Railway

Railway logs panel:
\`\`\`
# Buscar todos los errores de Gemini:
provider="gemini" AND level="error"

# Buscar request específico:
request_id="abc-123-def"

# Buscar latencias >5s:
event="llm_call_start" AND latency_ms>5000
\`\`\`

## Eventos estándar

| Evento | Campos | Cuándo usar |
|--------|--------|-------------|
| `llm_call_start` | provider, model, prompt_length | Antes de llamar LLM |
| `llm_call_success` | provider, tokens_in, tokens_out, latency_ms | LLM respondió OK |
| `llm_call_failed` | provider, error_type, retry_count | LLM falló |
| `request_completed` | method, path, status_code | Al terminar request HTTP |
| `video_generation_started` | job_id, provider | Usuario inicia generación |
| `video_generation_completed` | job_id, duration_s, file_size_mb | Video listo |
```

---

### Parte 2: Aislamiento de Tests (A6) - 2-3 horas

#### Problema Actual
```python
# tests/test_pasos_llm.py
# Tests comparten estado, fallan aleatoriamente si orden cambia
def test_generar_ficha():
    # Llama a base de datos REAL
    ficha = generar_ficha_completa(...)
    # Deja basura en BD
```

**Ya existe trabajo previo:**
- Rama `fase4-aislamiento-tests-golden-files` (commit 5db2518)
- Golden files en `/tests/golden/`

**Paso 2.1: Revisar estado de rama existente (15 min)**
```bash
git checkout fase4-aislamiento-tests-golden-files
git log --oneline -10
# Ver qué se implementó
```

**Paso 2.2: Evaluar qué falta (30 min)**
```python
# Leer tests y verificar:
# 1. ¿Usan fixtures de BD in-memory?
# 2. ¿Limpian estado después de cada test?
# 3. ¿Mockean llamadas a LLM?
# 4. ¿Golden files están actualizados?
```

**Paso 2.3: Implementar fixtures de BD aislada (60 min)**
```python
# Archivo: conftest.py (agregar)
import pytest
import tempfile
from pathlib import Path
from db_cloud import init_db


@pytest.fixture
def db_isolated():
    """
    Base de datos SQLite temporal para tests.
    Se crea antes de cada test, se destruye después.
    """
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)
    
    # Crear schema
    init_db(str(db_path))
    
    # Monkeypatch para que código use esta BD
    import os
    original_db = os.getenv("DATABASE_URL")
    os.environ["DATABASE_URL"] = f"file:{db_path}"
    
    yield db_path
    
    # Cleanup
    if original_db:
        os.environ["DATABASE_URL"] = original_db
    else:
        del os.environ["DATABASE_URL"]
    
    db_path.unlink()


@pytest.fixture
def mock_llm_call(monkeypatch):
    """
    Mockea llamadas a llm.orchestrator.call para evitar llamadas reales.
    Devuelve respuestas desde golden files.
    """
    from llm.types import LLMResponse
    import json
    
    def _mock_call(prompt: str, provider: str = "gemini", **kwargs):
        # Buscar golden file basado en prompt hash
        import hashlib
        prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
        golden_path = Path(f"tests/golden/llm_{prompt_hash}.json")
        
        if golden_path.exists():
            data = json.loads(golden_path.read_text())
            return LLMResponse(**data)
        
        # Fallback: respuesta genérica
        return LLMResponse(
            text='{"result": "mocked"}',
            parsed_json={"result": "mocked"},
            provider=provider,
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=10
        )
    
    from llm import orchestrator
    monkeypatch.setattr(orchestrator, "call", _mock_call)
```

**Paso 2.4: Actualizar tests para usar fixtures (45 min)**
```python
# Archivo: tests/test_pasos_llm.py
# ANTES:
def test_generar_ficha():
    ficha = generar_ficha_completa(...)
    assert ficha.duracion_s == 60

# DESPUÉS:
def test_generar_ficha(db_isolated, mock_llm_call):
    """Test aislado: BD temporal + LLM mockeado."""
    ficha = generar_ficha_completa(...)
    assert ficha.duracion_s == 60
    
    # Verificar que se guardó en BD aislada
    from db_cloud import get_conn
    conn = get_conn()
    rows = conn.execute("SELECT * FROM proyectos").fetchall()
    assert len(rows) == 1
```

**Paso 2.5: Regenerar golden files si obsoletos (30 min)**
```bash
# Script para actualizar golden files con respuestas reales
python tests/update_golden_files.py
```

```python
# Archivo: tests/update_golden_files.py (NUEVO)
"""
Regenera golden files llamando a LLMs reales.
Usar solo cuando prompts cambien.
"""
import json
from pathlib import Path
from llm.orchestrator import call

GOLDEN_DIR = Path("tests/golden")
GOLDEN_DIR.mkdir(exist_ok=True)

# Lista de prompts a capturar
prompts = [
    ("desglose_nueva_historia", "Genera una historia de TikTok sobre..."),
    ("expandir_idea", "Expande esta idea: Un perro que..."),
    # ... más prompts
]

for name, prompt in prompts:
    print(f"Capturando: {name}")
    response = call(prompt, provider="gemini", model="gemini-2.0-flash-exp")
    
    golden_file = GOLDEN_DIR / f"{name}.json"
    golden_file.write_text(json.dumps({
        "text": response.text,
        "parsed_json": response.parsed_json,
        "provider": response.provider,
        "model": response.model,
        "tokens_in": response.tokens_in,
        "tokens_out": response.tokens_out,
        "latency_ms": response.latency_ms
    }, indent=2, ensure_ascii=False))
    
    print(f"  ✅ Guardado en {golden_file}")
```

**Paso 2.6: Verificar tests en local (15 min)**
```bash
pytest tests/test_pasos_llm.py -v
pytest tests/test_historia.py -v
```

**Paso 2.7: Mergear rama fase4 a master (si  está lista) (10 min)**
```bash
git checkout master
git merge fase4-aislamiento-tests-golden-files
# Resolver conflictos si existen
git push origin master
```

---

### Parte 3: Limpieza de Código Muerto (M4) - 15 min

**Paso 3.1: Identificar archivos muertos (5 min)**
```bash
ls -la _*.py
# _check_unused.py
# _fix_ideas.py
# _fix_ideas2.py
# _probe_img.py
```

**Paso 3.2: Verificar si están importados (3 min)**
```bash
grep -r "_check_unused" src/ tests/
grep -r "_fix_ideas" src/ tests/
grep -r "_probe_img" src/ tests/
# Si no hay resultados: seguro para eliminar
```

**Paso 3.3: Mover a deprecados (5 min)**
```bash
mkdir -p scripts/deprecated
git mv _check_unused.py scripts/deprecated/
git mv _fix_ideas.py scripts/deprecated/
git mv _fix_ideas2.py scripts/deprecated/
git mv _probe_img.py scripts/deprecated/

git commit -m "chore: mover scripts de debug a deprecated"
```

**Paso 3.4: Limpiar Procfiles no usados (2 min)**
```bash
mkdir -p deployment/procfiles_legacy
git mv Procfile.webhook deployment/procfiles_legacy/
git mv Procfile.bot deployment/procfiles_legacy/
# Dejar solo: Procfile (Railway usa este)

git commit -m "chore: mover Procfiles legacy a deployment/"
```

---

## 📊 RESUMEN FASE 4

| Tarea | Tiempo | Archivos nuevos | Archivos modificados |
|-------|--------|-----------------|----------------------|
| **A3: Logging estructurado** | 3h | 3 (logging_config.py, request_id.py, LOGGING.md) | 5 (app.py, app_v2.py, bot_telegram.py, orchestrator.py, requirements.txt) |
| **A6: Aislamiento tests** | 2-3h | 1 (update_golden_files.py) | 2 (conftest.py, test_pasos_llm.py) |
| **M4: Limpieza** | 15min | 0 | 0 (solo git mv) |
| **TOTAL** | 5-6h | 4 | 7 |

---

## ✅ CHECKLIST DE EJECUCIÓN

### A3: Logging Estructurado
- [ ] Verificar uso actual de structlog
- [ ] Crear `src/logging_config.py`
- [ ] Integrar en `api/app.py`
- [ ] Integrar en `app_v2.py`
- [ ] Integrar en `bot_telegram.py`
- [ ] Migrar logs en `llm/orchestrator.py`
- [ ] Crear middleware `request_id.py`
- [ ] Actualizar `requirements.txt`
- [ ] Crear `docs/LOGGING.md`
- [ ] Commit y push

### A6: Aislamiento Tests
- [ ] Revisar rama `fase4-aislamiento-tests-golden-files`
- [ ] Evaluar qué falta
- [ ] Crear fixture `db_isolated` en `conftest.py`
- [ ] Crear fixture `mock_llm_call` en `conftest.py`
- [ ] Actualizar `test_pasos_llm.py`
- [ ] Crear `update_golden_files.py`
- [ ] Regenerar golden files (opcional)
- [ ] Ejecutar tests localmente
- [ ] Mergear rama fase4 (si aplica)
- [ ] Commit y push

### M4: Limpieza
- [ ] Identificar archivos `_*.py`
- [ ] Verificar que no estén importados
- [ ] Mover a `scripts/deprecated/`
- [ ] Mover Procfiles legacy a `deployment/`
- [ ] Commit y push

---

## 🎯 RESULTADO ESPERADO

### Después de Fase 4:
1. **Logs parseables en Railway:** Buscar por `request_id`, `provider`, `error_type`
2. **Tests confiables:** No más fallos aleatorios, cada test aislado
3. **Repo limpio:** Sin archivos huérfanos en raíz
4. **Tracing completo:** Request → LLM calls → Response con IDs consistentes

### Métricas:
- Tiempo promedio para debugging: **-50%** (logs estructurados)
- Flakiness de tests: **-80%** (aislamiento + mocks)
- Commits de "fix import": **0** (ya resuelto en Fase 2)

---

## 🔄 PRÓXIMOS PASOS (Fase 5)

Los siguientes problemas quedan para Fase 5:
- **A5:** Código duplicado en pipelines (refactor mayor, 1-2 días)
- **M1:** Migraciones versionadas con Alembic (1 día)
- **M2:** Calculadora de cuota LLM (3-4 horas)

---

**Generado:** 2024-12-21  
**Responsable:** Kiro (AI Agent)  
**Referencias:**
- `ESTADO_PROYECTO.md` - Auditoría inicial
- `PLAN_EJECUCION_DETALLADO.md` - Fases 1-3
- `RESUMEN_FASES_1_2_3.md` - Estado actual
