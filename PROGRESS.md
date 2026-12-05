# PROGRESS.md -- Estado actual del proyecto

> **Instrucción:** al iniciar cada sesión, pega este archivo en Claude/DeepSeek/Antigravity
> para que tengan contexto. Al cerrar la sesión, actualiza este archivo.

---

## ✅ S9 COMPLETADA -- 2026-12-05

**Pipeline completo funcionando de principio a fin con video real.**

### Resumen de todas las sesiones

| Sesión | Autor | Archivos clave | Tests |
|:--|:--|:--|:-:|
| S1 | Kiro | config, budget, db_schema, schemas | 24 |
| S2 | Claude | benchmark_p0a, main.py (check-env, benchmark-p0) | +6 |
| S3 | Kiro | supervisor.py (Job Object Windows) | +18 |
| S4 | Claude | preprocessor.py, transcriber.py | +12 |
| S5 | Claude | scene_segmenter.py, db.py | +179 |
| S6 | Claude | viral_rag.py (coseno numpy, sin Chroma) | +8 |
| S7 | Kiro | ollama_client.py, prompt_orchestrator.py | +19 |
| S8 | Claude | ingest_bd.py, plantilla_01.md.j2 | +7 |
| S9 | Kiro | main.py run, test_integration + fixes integración | +7 |
| **Total** | | | **280 ✅** |

### Run real exitoso

```
run_id=614a470ebe5d  plan=B1  dur=72s  estilo=TUTORIAL
  [1/6] Preprocesando vídeo...  30 frames · 94.7s · h264  ✅
  [2/6] Transcribiendo...       46 segmentos               ✅
  [3/6] Segmentando bloques...  13 bloques                 ✅
  [4/6] Buscando referencias RAG...                        ✅
  [5/6] Generando guion con Ollama...
        L2  ✅ · tesis generada
        L3a ✅ · 3 personajes · 3 utensilios
        L6  ✅ · anti-clonación ok
        L7a ✅ · título generado
  [6/6] Guardando en BD...                                 ✅
```

### Fixes de integración aplicados en S9

| Fix | Causa |
|:--|:--|
| Schema L2/L3a aplanado (sin `$defs`) | Ollama 0.6.x no compila schemas con referencias anidadas |
| Inyectar `run_id`/`estilo`/`duracion` en L2 | Son campos del pipeline, no del modelo |
| Enums `hook_categoria`/`cta_tipo` alineados | Schema no coincidía con Pydantic |
| `_validar_rehooks` movido a `scene_segmenter` | `EsqueletoGuion` es un borrador; re_hooks los garantiza el segmentador |
| `nombre_es`/`descripcion_es` opcionales | El modelo genera en EN; ES es traducción posterior |
| `titulo_1/2/3` max_length 100→150 | Títulos TikTok reales superan 100 chars |
| `viral_rag` usa `titulo_original` en vez de `run_id` | `guiones_virales` no tiene columna `run_id` |
| `log_error` usa `codigo_error` | Nombre real de la columna en el schema |
| Ollama actualizado 0.40.21→0.6.8 | `qwen3:1b` y schemas complejos requieren versión nueva |
| `RAM_ABORT_PCT` 90→95 | Host con 16 GB llega al 91% con el pipeline corriendo |

---

## Estado del entorno

| Componente | Versión | Estado |
|:--|:--|:--|
| Python | 3.12.10 | ✅ |
| FFmpeg | 9.1 | ✅ (symlink en System32) |
| Ollama | 0.6.8 | ✅ |
| `qwen3:4b` | 2.5 GB | ✅ |
| `bge-m3` | 1.2 GB | ✅ |
| `qwen2.5vl:3b` | — | ❌ requiere Ollama ≥0.7.x |

---

## Pendientes para v1.1

Ver `C:\Users\danie\Desktop\PENDIENTES.md` para la lista completa. Los más importantes:

| # | Pendiente | Cuándo |
|:--|:--|:--|
| P1 | `qwen2.5vl:3b` + `think=False` | Ollama ≥0.7.x (en ~2 semanas) |
| P2 | Modo híbrido Gemini API (§9 blueprint) | Inicio de v1.1 si RAM sigue ajustada |
| P3 | Variables de entorno Ollama (`FLASH_ATTENTION`, `KV_CACHE_TYPE`) | Esta semana |
| P4 | `RAM_ABORT_PCT` volver a 90 | Después de 2-3 runs estables |

---

## Cómo correr el pipeline

```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\python src\main.py run "ruta\al\video.mp4" --duracion 72 --estilo TUTORIAL
```

Flags opcionales:
- `--tesis "idea central"` para guiar el guion
- `--plan A` para 60 frames en vez de 30
- `--notify` para modo desatendido (sin UI)

**Nota:** cerrar el navegador antes de correr libera ~0.8 GB de RAM.

---

## Calidad del guion actual

El título y la tesis son genéricos porque el RAG está vacío. Para mejorar:
1. Preparar CSV con guiones virales reales (`plantilla_etiquetado.csv`)
2. Ingestar: `.\.venv\Scripts\python src\main.py ingest plantilla_etiquetado.csv`
3. Los siguientes runs usarán esos guiones como referencia

---

## Tests

```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\pytest tests\ -q
# 280 passed
```

---

## Próximo hito: v1.1

| Tarea | Responsable |
|:--|:--|
| UI Streamlit | Antigravity |
| Ingestar guiones reales (CSV etiquetado) | Tú |
| Plantillas Jinja2 02-06 | Claude |
| `think=False` cuando Ollama ≥0.7 | Kiro |
| `qwen2.5vl:3b` para visión real (L1) | Kiro |
| Modo híbrido Gemini si RAM insuficiente | Kiro + Antigravity |
