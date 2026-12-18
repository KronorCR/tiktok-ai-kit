import sys
sys.path.insert(0, 'src')

from llm.metrics import obtener_metricas_periodo

try:
    metrics = obtener_metricas_periodo(7)
    print(f"✅ Métricas cargadas OK")
    print(f"   Total llamadas: {metrics['total_calls']}")
    print(f"   Total tokens: {metrics['total_tokens']}")
    print(f"   Success rate: {metrics['success_rate']:.1%}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
