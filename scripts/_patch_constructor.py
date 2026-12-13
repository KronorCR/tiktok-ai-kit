"""
Reemplaza el cuerpo de _construir_prompt_desglose en pasos_llm.py
para que delegue en build_desglose_request de llm/steps.py.
"""
import pathlib, re

path = pathlib.Path(r'C:\ProyectoTikTok\src\pasos_llm.py')
src = path.read_text(encoding='utf-8')

# Localizar el inicio y el fin de la función
start_marker = 'def _construir_prompt_desglose(proyecto: dict[str, Any]) -> list[dict[str, str]]:'
end_marker = '\ndef generar_desglose_ollama('

start_idx = src.find(start_marker)
end_idx = src.find(end_marker, start_idx)

if start_idx == -1:
    raise RuntimeError('start_marker not found')
if end_idx == -1:
    raise RuntimeError('end_marker not found')

# Preservar newlines before end_marker
old_body = src[start_idx:end_idx]
print(f'Replacing function body ({len(old_body)} chars)')

new_body = '''def _construir_prompt_desglose(proyecto: dict[str, Any]) -> list[dict[str, str]]:
    """Wrapper de compatibilidad: delega en build_desglose_request (fuente única).

    build_desglose_request es el constructor canónico del prompt de desglose.
    Esta función convierte su LLMRequest en el formato de mensajes que espera Ollama,
    para que el respaldo Ollama y el camino principal (orquestador Gemini) usen
    exactamente el mismo prompt.
    """
    from llm.steps import build_desglose_request as _build_desglose
    req = _build_desglose(proyecto, provider="ollama")
    return [
        {"role": "system", "content": req.system},
        {"role": "user",   "content": req.prompt},
    ]
'''

src_new = src[:start_idx] + new_body + src[end_idx:]
path.write_text(src_new, encoding='utf-8')
print('Done. New function length:', len(new_body), 'chars')
