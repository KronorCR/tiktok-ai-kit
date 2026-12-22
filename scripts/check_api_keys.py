"""
Script de diagnóstico para verificar API keys y configuración LLM.
Ejecutar antes de desplegar a Railway para detectar problemas.

Uso:
    python scripts/check_api_keys.py
"""
import os
import sys
from pathlib import Path

# Setup imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def check_env_var(name: str, required: bool = False) -> tuple[bool, str]:
    """Verifica si una variable de entorno está configurada."""
    value = os.getenv(name)
    
    if value:
        # Ocultar valor real, mostrar solo prefijo
        prefix = value[:8] if len(value) > 8 else value[:4]
        masked = f"{prefix}..." if len(value) > 8 else value
        return True, f"✅ {name}={masked}"
    elif required:
        return False, f"❌ {name} no configurada (REQUERIDA)"
    else:
        return False, f"⚠️  {name} no configurada (opcional)"


def check_feature_flags():
    """Verifica feature flags de providers."""
    flags = {
        "ENABLE_GROQ": os.getenv("ENABLE_GROQ", "").lower() == "true",
        "ENABLE_GEMINI": os.getenv("ENABLE_GEMINI", "").lower() == "true",
        "ENABLE_OPENROUTER": os.getenv("ENABLE_OPENROUTER", "").lower() == "true",
        "ENABLE_DEEPSEEK": os.getenv("ENABLE_DEEPSEEK", "").lower() == "true",
        "ENABLE_COHERE": os.getenv("ENABLE_COHERE", "").lower() == "true",
    }
    
    enabled = [name for name, value in flags.items() if value]
    disabled = [name for name, value in flags.items() if not value]
    
    return enabled, disabled


def test_orchestrator():
    """Intenta importar y verificar orchestrator."""
    try:
        from llm import orchestrator
        from llm.types import LLMRequest
        
        # Intentar listar providers disponibles
        # (esto requeriría acceso a _PROVIDERS_CONFIG, simplificamos)
        return True, "✅ Orchestrator importado correctamente"
    except ImportError as e:
        return False, f"❌ Error importando orchestrator: {e}"
    except Exception as e:
        return False, f"⚠️  Orchestrator importado pero error al verificar: {e}"


def main():
    print("=" * 60)
    print("DIAGNÓSTICO DE CONFIGURACIÓN LLM")
    print("=" * 60)
    print()
    
    # 1. API Keys
    print("1. API Keys:")
    print("-" * 60)
    
    keys_check = [
        ("GROQ_API_KEY", False),
        ("GEMINI_API_KEY", False),
        ("OPENROUTER_API_KEY", False),
        ("DEEPSEEK_API_KEY", False),
        ("COHERE_API_KEY", False),
    ]
    
    keys_found = 0
    for key_name, required in keys_check:
        ok, msg = check_env_var(key_name, required)
        print(f"  {msg}")
        if ok:
            keys_found += 1
    
    print()
    
    # 2. Feature Flags
    print("2. Feature Flags:")
    print("-" * 60)
    
    enabled, disabled = check_feature_flags()
    
    if enabled:
        print(f"  ✅ Providers habilitados: {', '.join(enabled)}")
    else:
        print("  ⚠️  Ningún provider habilitado explícitamente (usarán default)")
    
    if disabled:
        print(f"  ❌ Providers deshabilitados: {', '.join(disabled)}")
    
    print()
    
    # 3. Base de datos
    print("3. Base de Datos:")
    print("-" * 60)
    
    turso_ok, turso_msg = check_env_var("TURSO_DATABASE_URL", required=False)
    token_ok, token_msg = check_env_var("TURSO_AUTH_TOKEN", required=False)
    
    print(f"  {turso_msg}")
    print(f"  {token_msg}")
    
    print()
    
    # 4. R2 Storage
    print("4. R2 Storage (CloudFlare):")
    print("-" * 60)
    
    r2_checks = [
        ("R2_ACCOUNT_ID", False),
        ("R2_ACCESS_KEY_ID", False),
        ("R2_SECRET_ACCESS_KEY", False),
        ("R2_BUCKET_NAME", False),
    ]
    
    for key_name, required in r2_checks:
        ok, msg = check_env_var(key_name, required)
        print(f"  {msg}")
    
    print()
    
    # 5. Orchestrator
    print("5. Orchestrator LLM:")
    print("-" * 60)
    
    orch_ok, orch_msg = test_orchestrator()
    print(f"  {orch_msg}")
    
    print()
    
    # 6. Resumen y Recomendaciones
    print("=" * 60)
    print("RESUMEN Y RECOMENDACIONES")
    print("=" * 60)
    print()
    
    if keys_found == 0:
        print("❌ CRÍTICO: Ninguna API key configurada.")
        print("   Acción: Configura al menos GROQ_API_KEY o GEMINI_API_KEY")
        print()
    elif keys_found == 1:
        print("⚠️  ADVERTENCIA: Solo 1 API key configurada.")
        print("   Recomendación: Configura al menos 2 providers como fallback")
        print("   Sugerido: GROQ_API_KEY + GEMINI_API_KEY (ambos gratuitos)")
        print()
    else:
        print(f"✅ OK: {keys_found} API keys configuradas")
        print()
    
    # Recomendaciones específicas para Railway Free
    print("CONFIGURACIÓN RECOMENDADA PARA RAILWAY FREE TIER:")
    print("-" * 60)
    print("# Providers rápidos y gratuitos")
    print("ENABLE_GROQ=true")
    print("ENABLE_GEMINI=true")
    print("GROQ_API_KEY=gsk_...")
    print("GEMINI_API_KEY=AIza...")
    print()
    print("# Desactivar providers lentos (causan timeout en Railway Free)")
    print("ENABLE_DEEPSEEK=false")
    print("ENABLE_COHERE=false")
    print()
    print("# OpenRouter (opcional, de pago)")
    print("ENABLE_OPENROUTER=false")
    print("# OPENROUTER_API_KEY=sk-or-...")  # Solo si tienes créditos
    print()
    print("=" * 60)
    print()
    
    # Verificar si estamos en Railway
    if os.getenv("RAILWAY_ENVIRONMENT"):
        print("🚂 Detectado entorno Railway")
        env_name = os.getenv("RAILWAY_ENVIRONMENT", "unknown")
        print(f"   Environment: {env_name}")
        print()


if __name__ == "__main__":
    main()
