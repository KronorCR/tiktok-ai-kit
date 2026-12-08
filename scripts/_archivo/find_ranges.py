"""Encuentra los rangos exactos de las 4 funciones de historia en app_v2.py."""
lines = open('src/app_v2.py', encoding='utf-8').readlines()

targets = [
    'def _ollama_chat_con_timeout',
    'def _construir_prompt_3_versiones',
    'def generar_3_versiones_ollama',
    'def sintetizar_versiones_base_desde_ficha',
    'def _limpiar_claves_ui_sesion',
]

for t in targets:
    hits = [i for i, l in enumerate(lines) if l.strip().startswith(t)]
    for start in hits:
        end = start + 1
        while end < len(lines):
            s = lines[end]
            if s and not s[0].isspace() and s.strip():
                if s.strip().startswith(('def ', 'class ', '@', 'SCHEMA_', 'if __name__')):
                    break
            end += 1
        print(f'L{start+1}-L{end}: {t}')
