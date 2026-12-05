# PROGRESS.md -- Estado actual del proyecto

> **Instrucción:** al iniciar cada sesión, pega este archivo en Claude/DeepSeek/Antigravity
> para que tengan contexto. Al cerrar la sesión, actualiza este archivo.

---

## Sesión actual: S1 ✅ COMPLETADA

**Fecha:** 2026-12-05
**Objetivo:** Entorno reproducible + núcleo de código con tests en verde.

### Hecho en S1

| Ítem | Estado |
|:--|:-:|
| Python 3.12 instalado (winget) | ✅ |
| FFmpeg 9.1 instalado (winget) | ✅ |
| Ollama 0.40.21 instalado (winget) | ✅ |
| Modelo `qwen3:4b` (2.5 GB) descargado | ✅ |
| Modelo `bge-m3` (1.2 GB) descargado | ✅ |
| Modelo `qwen2.5vl:3b` (3.2 GB) descargado | ✅ |
| `C:\ProyectoTikTok` creado con estructura completa | ✅ |
| venv `.venv` con todas las dependencias | ✅ |
| `pip check` limpio | ✅ |
| `src/config.py` -- constantes únicas | ✅ |
| `src/budget.py` -- cifras verificables | ✅ |
| `src/db_schema.sql` -- esquema SQLite completo | ✅ |
| `src/schemas.py` -- modelos Pydantic + validadores re-hooks | ✅ |
| `tests/test_budget.py` -- 6 tests | ✅ |
| `tests/test_schemas.py` -- 18 tests | ✅ |
| **24/24 tests en verde** | ✅ |
| Primer commit en git | ✅ |

### Go/No-Go S1
- [x] `budget.py --check` verde
- [x] `pip check` limpio
- [x] 3 modelos descargados
- [x] 24/24 tests en verde

**→ S1 APROBADA. Listo para S2 (P0-A benchmark).**

---

## Próxima sesión: S2

**Objetivo:** Ejecutar P0-A (benchmark de hardware).

**Qué hace Kiro en S2:**
1. Escribe `src/benchmark_p0a.py` -- mide `tg`, `pp`, RAM, térmica con/sin `format`.
2. Escribe `src/main.py` con comando `check_env` y `benchmark_p0`.
3. Escribe `src/db.py` -- helper SQLite (PRAGMAs, conexión).

**Qué haces tú en S2:**
1. Ejecutar `python src/main.py check_env` y pegar el resultado.
2. Ejecutar el benchmark con un vídeo de 30 s y uno de 60 s.
3. Pegar `p0a.json` para decidir Plan L1 (A, B1 o B2).

---

## Decisiones pendientes (cerrar antes de S3)

| Decisión | Bloqueante para |
|:--|:--|
| Plan L1 (A / B1 / B2) basado en tg medido | S3 en adelante |
| Tope global real (1.5× E2E medido) | S3 en adelante |
| Margen RAM real con UI abierta | S3 en adelante |
| P0-B: Flow acepta 1080p en 4/6 s? | S5 |

---

## Estructura de archivos creados en S1

```
C:\ProyectoTikTok\
├── .venv\                  ← Python 3.12 con todas las deps
├── src\
│   ├── __init__.py
│   ├── config.py           ← FUENTE ÚNICA de constantes
│   ├── budget.py           ← FUENTE ÚNICA de cifras
│   ├── db_schema.sql       ← Esquema SQLite
│   └── schemas.py          ← Modelos Pydantic + validadores
├── tests\
│   ├── __init__.py
│   ├── test_budget.py      ← 6 tests ✅
│   └── test_schemas.py     ← 18 tests ✅
├── data\
│   ├── db\backups\
│   ├── db\chroma\
│   ├── input_videos\
│   └── guiones_virales\
├── logs\
├── conftest.py             ← sys.path para pytest
├── .gitignore
├── .python-version         ← 3.12
├── requirements.txt
└── PROGRESS.md
```

---

## Modelos Ollama instalados

| Modelo | Tamaño | Uso |
|:--|:--|:--|
| `qwen3:4b` | 2.5 GB | L2, L3a, L3b, L6, L7a, L7b |
| `bge-m3` | 1.2 GB | Embeddings (RAG, anti-clonación) |
| `qwen2.5vl:3b` | 3.2 GB | L1 (visión), L5 (QA visual) |

---

## Comando rápido para verificar que todo sigue ok

```powershell
cd C:\ProyectoTikTok
.\.venv\Scripts\pytest tests\ -v
```
