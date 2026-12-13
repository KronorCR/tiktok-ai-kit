# tests/test_encoding_tildes.py
"""Detecta el patron ?Letra (signo de interrogacion sin su par de apertura)
que aparece cuando un archivo se guarda en cp1252 y se lee como UTF-8.
Esos textos llegan a los prompts de Veo como dialogo roto."""
import pathlib, re

SRC = pathlib.Path(__file__).parent.parent / "src"
# Patron: ? seguido de letra mayuscula o letra con tilde (sin ser URL ni regex)
PATRON = re.compile(r'\?[A-Za-z\xe1\xe9\xed\xf3\xfa\xfc\xc1\xc9\xcd\xd3\xda\xdc\xf1\xd1]')
EXCLUIR = re.compile(r'(https?://|re\.compile|pattern=|Pattern|regex|r".*")', re.IGNORECASE)

ARCHIVOS = [
    "pasos_llm.py", "historia.py", "pipeline_utils.py", "produccion.py",
    "llm/steps.py", "llm/validators.py", "llm/revisor.py",
    "ui/pasos_inicio.py", "ui/pasos_produccion.py",
]


def test_no_signo_interrogacion_sin_apertura():
    """Ninguna cadena de texto en src/ tiene ?Letra sin el par de apertura (¿)."""
    fallos = []
    for nombre in ARCHIVOS:
        ruta = SRC / nombre
        if not ruta.exists():
            continue
        for i, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            # Ignorar comentarios y líneas con patrones técnicos
            stripped = linea.strip()
            if stripped.startswith("#") or EXCLUIR.search(stripped):
                continue
            if PATRON.search(stripped):
                fallos.append(f"{nombre}:{i}: {stripped[:100]}")
    assert not fallos, (
        "Textos con '?Letra' sin apertura '¿' (encoding roto que llega a prompts Veo):\n"
        + "\n".join(fallos)
    )