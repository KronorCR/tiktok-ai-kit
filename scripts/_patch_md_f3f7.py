"""Patch pipeline_tiktok_ai_kit.md with Fase 3-7 changes."""
import re

MD = r"C:\Users\danie\Desktop\pipeline_tiktok_ai_kit.md"
content = open(MD, encoding="utf-8").read()

# 1. Update header: tests count and commit
content = content.replace(
    "**Tests:** 624 en verde",
    "**Tests:** 655 en verde",
)
content = content.replace(
    "Commit b372b03 -- head de master",
    "Commit 2e297da -- head de master",
)

# 2. Insert F3-F7 bug rows before the closing --- after the bugs table
NEW_BUGS = """| `invalidar_desde` ausente | Cambiar video/modo no limpiaba ficha ni desglose; datos del video anterior se arrastraban | `src/pipeline_utils.py` → `invalidar_desde(proyecto, desde_paso)` llamado en 4 puntos de `pasos_inicio.py` |
| Botón segunda parte sin video marcaba paso completo | Borraba `video_referencia` y marcaba `inicio` como completo | Ahora muestra warning; no marca paso ni borra video |
| Validador exigía todos los personajes de la ficha | En `nueva_historia`/`segunda_parte`, personajes extra de la ficha causaban fallos innecesarios | `validar_desglose(..., modo=)`: modos de continuación usan solo los personajes de la versión |
| `validar_continuacion` inexistente | No había validación determinista de que la parte 2 continuara el cliffhanger | Nueva `validar_continuacion()`: Jaccard ≤ 30 % + ≥ 2 tokens del cliffhanger, sin LLM |
| Revisor aprobaba en silencio sin `GROQ_API_KEY` | Sin clave el revisor devolvía `True` con solo un WARNING en log | Devuelve instrucción visible `"⚠️ Revisor no disponible (sin GROQ_API_KEY)"` |
| Fallback Groq directo en desglose (trunca salidas largas) | Si el orquestador fallaba, Groq recibía el prompt completo y truncaba el JSON | Eliminado; ahora lanza `RuntimeError` legible |
| `parte_activa = 1` aunque parte 1 fallara | Multipart: parte activa siempre era 1 aunque no tuviera escenas | `parte_activa` = primer índice con escenas válidas; partes fallidas tienen `_estado='fallida'` |
| Guard de duración no reintentaba | Suma < 85 % del objetivo solo emitía aviso sin reintentar | Lanza `ValueError` con instrucción numérica exacta (N escenas extra) si quedan reintentos |
| `camera_lock` texto libre, `anime` con `"0.05x speed max"` | 24 textos distintos difíciles de mantener; velocidad sin sentido para Veo | Campo `camera_policy` (5 valores); `camera_lock` generado canónicamente; anime → `"very slow push-in"` |
| `style_prompt` desbalanceados (152-685 chars) | Prompts demasiado cortos o largos, rendimiento desigual en Veo | Rebalanceados a 150-350 chars (7 reescritos: animales, piedra, fruta_disney, fruta_humana, humano_inspirado_fruta, bubble_tea, original) |
| `test_fase_a.py` y `mockups/` en la raíz | Ensuciaban la raíz del repo | Movidos a `scripts/`; `pytest` a `requirements-dev.txt`; BOM eliminado de `requirements.txt`; añadidos `.gitattributes` y `.editorconfig` |
"""

# Insert before the closing --- of bugs section (line 507 = "---")
MARKER = "| `max_words_per_clip` fijo en 23"
if MARKER in content:
    idx = content.index(MARKER)
    end_of_line = content.index("\n", idx) + 1
    content = content[:end_of_line] + NEW_BUGS + content[end_of_line:]
    print("Inserted bug rows after last existing bug")
else:
    print("WARNING: marker not found")

# 3. Update total tests
content = content.replace(
    "| **Total** | **624** | **~62 s** |",
    "| **Total** | **655** | **~90 s** |",
)

# 4. Update footer
content = re.sub(
    r"commit `[0-9a-f]{7}`",
    "commit `2e297da`",
    content,
)

open(MD, "w", encoding="utf-8").write(content)
print("Done")
