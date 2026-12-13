# tests/test_encoding_tildes.py
"""Detecta caracteres de interrogacion sin apertura que indican encoding roto.
Dos patrones:
  ?Letra  -- e.g. '?Qué' cuando cp1252 se lee como UTF-8
  Letra?  -- e.g. 'entre s? y' cuando un caracter tildeado se truncó
Esos textos llegan a los prompts de Veo como dialogo roto."""
import pathlib, re

SRC = pathlib.Path(__file__).parent.parent / "src"

# ?Letra: interrogacion sin apertura antes de mayuscula o vocal tildada
PATRON_INICIO = re.compile(r'\?[A-Za-z\xe1\xe9\xed\xf3\xfa\xfc\xc1\xc9\xcd\xd3\xda\xdc\xf1\xd1]')
# Letra_de_acento? espacio Letra: solo vocales o ñ seguidas de ? (ej: 's?' = 'sí' truncado)
# Excluye consonantes normales (real?, etc.) y variables matemáticas
PATRON_TILDE = re.compile(r'[aeiouáéíóúñAEIOUÁÉÍÓÚÑ]\?\s+[a-záéíóúñ]')

EXCLUIR = re.compile(r'(https?://|re\.compile|pattern=|Pattern|regex|r".*"|#)', re.IGNORECASE)


def test_no_signo_interrogacion_sin_apertura():
    """Ningún .py en src/ tiene ?Letra ni Letra?-espacio (encoding roto que llega a Veo)."""
    fallos = []
    for ruta in sorted(SRC.rglob("*.py")):
        nombre = ruta.relative_to(SRC).as_posix()
        for i, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            stripped = linea.strip()
            if not stripped or stripped.startswith("#") or EXCLUIR.search(stripped):
                continue
            if PATRON_INICIO.search(stripped) or PATRON_TILDE.search(stripped):
                fallos.append(f"{nombre}:{i}: {stripped[:100]}")
    assert not fallos, (
        "Textos con encoding roto (?Letra o Letra?-espacio) en src/:\n"
        + "\n".join(fallos)
    )