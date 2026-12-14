"""Check for UTF-8 BOM in key source files."""
import os

files = [
    "src/pasos_llm.py",
    "src/pipeline_utils.py",
    "src/llm/validators.py",
    "src/llm/revisor.py",
    "src/llm/steps.py",
    "requirements.txt",
    "requirements-dev.txt",
]

BOM = b"\xef\xbb\xbf"
for f in files:
    if not os.path.exists(f):
        print(f"MISSING: {f}")
        continue
    data = open(f, "rb").read(3)
    if data == BOM:
        print(f"BOM:     {f}")
    else:
        print(f"OK:      {f}")
