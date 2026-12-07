# PROGRESS.md -- Estado actual del proyecto

> **Instrucción:** al iniciar cada sesión, pega este archivo en Claude/DeepSeek/Antigravity
> para que tengan contexto. Al cerrar la sesión, actualiza este archivo.

---

## ✅ S12 COMPLETADA -- 2026-12-06

**UI Streamlit funcionando. Pipeline accesible sin terminal.**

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
| S10 | Kiro | Primer guion RAG ingresado, prompt Gemini definido | — |
| S11 | Claude + Kiro | plantillas 02-06 (HISTORIA/LISTA/DRAMA/REACCION/EDUCATIVO) | +15 |
| S12 | Antigravity + Kiro | src/app.py (UI Streamlit), fixes truncado L3a/L7a, lock botón | — |
| S13 | Tú + Kiro | RAG base: 12 guiones ingresados (COMEDIA×5, DRAMA×5, HISTORIA×1) | — |
| S14 | Kiro + Antigravity | app_v2.py Pasos 0-5 (Inicio/Estilo/Historia/Desglose/Personajes/Escenarios), selector idioma+duración en ambas apps | +10 |
| S15 | Antigravity + Kiro | app_v2.py Pasos 6-8 (Animación/Título+Portada/Publicación+ZIP), flujo completo 0→8 | +6 |
| **Total** | | | **316 ✅** |

### Runs exitosos desde UI

| run_id | Estilo | Duración | Tiempo |
|:--|:--|:--|:--|
| 614a470ebe5d | TUTORIAL | 72s | 173.9s |
| 46c4a003e389 | DRAMA | 72s | 755.2s |
| 12a0d718d381 | DRAMA | 63s | 272.6s |

### Fixes de S10-S12

| Fix | Causa |
|:--|:--|
| `descripcion_en/es` max_length 250→500 en PersonajeEsqueleto | Modelo genera descripciones largas |
| `descripcion_portada` max_length 300→500 en ResultadoTitulos | Ídem |
| Truncado automático antes de validar (L3a y L7a) | Evita ERR_JSON_SCHEMA por longitud |
| Detección de éxito por `returncode == 0` en app.py | Símbolo ✓ llegaba con encoding distinto en Windows |
| Botón "Generar" deshabilitado mientras corre el pipeline | Evita runs paralelos que corrompen el preproceso |
| Plantillas 02-06 conectadas al pipeline por estilo | `etapa_l2` usa la plantilla Jinja2 correcta según `--estilo` |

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

## Cómo correr la UI

```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\streamlit run src\app.py --browser.gatherUsageStats false
```

Abre en `http://localhost:8501`. Tres pestañas: **Generar guion**, **Historial**, **Ingestar RAG**.

## Cómo correr el pipeline por CLI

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

## Estado del RAG

**12 guiones ingresados (base inicial) -- RAG al ~50%, funcional pero no completo.**

Los guiones cubren: COMEDIA (5), DRAMA (5), HISTORIA (1), y un mix. Para mejorar la calidad del guion generado se necesitan más referencias, especialmente por estilo.

| Estilo | Guiones actuales | Recomendado |
|:--|:-:|:-:|
| COMEDIA | 5 | 10+ |
| DRAMA | 5 | 10+ |
| HISTORIA | 1 | 5+ |
| TUTORIAL | 0 | 5+ |
| LISTA | 0 | 3+ |
| REACCION | 0 | 3+ |
| EDUCATIVO | 0 | 3+ |

Para agregar más:
1. Usa el prompt en `C:\ProyectoTikTok\docs\prompt_gemini_guiones.md` con Gemini
2. Arma el CSV con encabezado: `titulo_original,idioma_origen,duracion_s,estilo,guion_completo,notas`
3. Ingesta desde la UI (pestaña "Ingestar RAG") o por CLI:
   `.\.venv\Scripts\python src\ingest_bd.py ingest --rebuild-chroma`

---

## Tests

```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\pytest tests\ -q
# 295 passed
```

---

## Pendientes para v1.1

| # | Pendiente | Cuándo |
|:--|:--|:--|
| P1 | `qwen2.5vl:3b` + `think=False` | Ollama ≥0.7.x |
| P2 | Ingestar guiones reales al RAG (CSV etiquetado) | Tú con Gemini |
| P3 | Variables de entorno Ollama (`FLASH_ATTENTION`, `KV_CACHE_TYPE`) | Esta semana |
| P4 | Modo híbrido Gemini API si RAM insuficiente | v1.2 |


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
