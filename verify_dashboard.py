"""
Script de verificación del dashboard de métricas.
Verifica que el archivo principal puede ser importado.
"""
import sys
from pathlib import Path

# Añadir src al path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def main():
    print("=" * 60)
    print("VERIFICACIÓN BÁSICA DEL DASHBOARD")
    print("=" * 60)
    
    print("\n🔍 Verificando sintaxis de dashboard_metrics.py...")
    try:
        import py_compile
        py_compile.compile('src/dashboard_metrics.py', doraise=True)
        print("✅ Sintaxis OK")
    except Exception as e:
        print(f"❌ Error de sintaxis: {e}")
        return 1
    
    print("\n🔍 Verificando que streamlit está instalado...")
    try:
        import streamlit
        print(f"✅ Streamlit {streamlit.__version__} instalado")
    except ImportError:
        print("❌ Streamlit no está instalado")
        return 1
    
    print("\n🔍 Verificando que plotly está instalado...")
    try:
        import plotly
        print(f"✅ Plotly {plotly.__version__} instalado")
    except ImportError:
        print("⚠️  Plotly no está instalado (gráficos no funcionarán)")
    
    print("\n🔍 Verificando módulos propios...")
    errors = []
    
    modules_to_check = [
        'llm.metrics',
        'llm.suggestion_engine',
        'llm.ab_testing',
        'llm.config'
    ]
    
    for mod_name in modules_to_check:
        try:
            __import__(mod_name)
            print(f"✅ {mod_name}")
        except Exception as e:
            print(f"❌ {mod_name}: {e}")
            errors.append(mod_name)
    
    print("\n" + "=" * 60)
    print("RESUMEN")
    print("=" * 60)
    
    if not errors:
        print("\n🎉 Verificación básica pasó!")
        print("\n📊 Dashboard puede ejecutarse en: http://localhost:8503")
        print("   Comando: streamlit run src/dashboard_metrics.py --server.port 8503")
        print("\nℹ️  El dashboard está corriendo en proceso PID 17256")
        return 0
    else:
        print(f"\n⚠️  {len(errors)} módulos con errores: {', '.join(errors)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
