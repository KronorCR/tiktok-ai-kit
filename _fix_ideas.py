from pathlib import Path

src = Path(r"C:\ProyectoTikTok\src\historia.py")
code = src.read_text(encoding="utf-8")

MARKER_START = '    except Exception:\n        pass\n\n    if not texto:\n        try:\n            import groq as _groq_sdk'
MARKER_END   = "        raise RuntimeError(\"No se pudieron generar ideas (Gemini y Groq fallaron)\")"

start_idx = code.find(MARKER_START)
end_idx   = code.find(MARKER_END, start_idx) + len(MARKER_END)

if start_idx == -1:
    print("MARKER NOT FOUND")
else:
    replacement = (
        '    except Exception as _e:\n'
        '        import logging as _log\n'
        '        _log.getLogger(__name__).warning("_generar_3_ideas: orquestador fallo: %s", _e)\n'
        '\n'
        '    if not texto:\n'
        '        raise RuntimeError("No se pudieron generar ideas (Gemini y Groq fallaron)")'
    )
    code = code[:start_idx] + replacement + code[end_idx:]
    src.write_text(code, encoding="utf-8")
    print("OK")
