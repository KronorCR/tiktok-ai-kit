"""
Runner simplificado: inicia servidor FastAPI y ejecuta test navegación
Usa with_server.py para gestionar el servidor automáticamente
"""

from pathlib import Path
import subprocess
import sys

# Paths
REPO_ROOT = Path(__file__).parent.parent.parent
TEST_SCRIPT = REPO_ROOT / 'scripts' / 'testing' / 'test_navegacion_completa.py'
WITH_SERVER = REPO_ROOT / 'scripts' / 'testing' / 'with_server.py'

def main():
    print("🚀 Iniciando test navegación completa con servidor FastAPI")
    print("=" * 60)
    
    # Verificar que with_server.py existe
    if not WITH_SERVER.exists():
        print(f"❌ No encontrado: {WITH_SERVER}")
        print("   Verifica que el skill webapp-testing provee with_server.py")
        return 1
    
    # Comando para with_server.py
    cmd = [
        sys.executable,
        str(WITH_SERVER),
        '--server', 'python backend/main.py',
        '--port', '8000',
        '--',
        sys.executable,
        str(TEST_SCRIPT)
    ]
    
    print(f"📝 Comando: {' '.join(cmd)}")
    print()
    
    # Ejecutar
    result = subprocess.run(cmd, cwd=str(REPO_ROOT))
    
    if result.returncode == 0:
        print("\n✅ Test completado exitosamente")
    else:
        print(f"\n❌ Test falló (exit code {result.returncode})")
    
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
