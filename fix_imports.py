"""
Corrige imports relativos en src/ para que funcionen tanto en local como en Railway.
"""
import re
from pathlib import Path

# Mapeo de módulos a corregir
REPLACEMENTS = [
    (r'^from llm\.', 'from src.llm.'),
    (r'^from llm ', 'from src.llm '),
    (r'^from db_cloud ', 'from src.db_cloud '),
    (r'^from audio\.', 'from src.audio.'),
    (r'^from audio ', 'from src.audio '),
    (r'^from imagen\.', 'from src.imagen.'),
    (r'^from imagen ', 'from src.imagen '),
    (r'^from video\.', 'from src.video.'),
    (r'^from video ', 'from src.video '),
    (r'^from utils\.', 'from src.utils.'),
    (r'^from utils ', 'from src.utils '),
]

def fix_file(filepath: Path):
    """Corrige imports en un archivo Python."""
    content = filepath.read_text(encoding='utf-8')
    original = content
    
    for pattern, replacement in REPLACEMENTS:
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
    
    if content != original:
        filepath.write_text(content, encoding='utf-8')
        print(f"✓ {filepath}")
        return True
    return False

def main():
    src_dir = Path('src')
    fixed_count = 0
    
    for py_file in src_dir.rglob('*.py'):
        if fix_file(py_file):
            fixed_count += 1
    
    print(f"\n{fixed_count} archivos corregidos")

if __name__ == '__main__':
    main()
