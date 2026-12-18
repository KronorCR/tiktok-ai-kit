"""
Script de testing rápido para el bot de Telegram
Verifica conectividad sin iniciar el bot completo
"""
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "https://tiktok-ai-kit.railway.app/api")
API_KEY = os.getenv("API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


def test_env_vars():
    """Verifica variables de entorno."""
    print("🔍 Verificando variables de entorno...")
    
    checks = {
        "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
        "API_KEY": API_KEY,
        "API_URL": API_URL
    }
    
    all_ok = True
    for name, value in checks.items():
        if value:
            masked = value[:10] + "..." if len(value) > 10 else value
            print(f"  ✅ {name}: {masked}")
        else:
            print(f"  ❌ {name}: NO CONFIGURADO")
            all_ok = False
    
    return all_ok


def test_api_health():
    """Verifica que la API responda."""
    print("\n🏥 Verificando health de la API...")
    
    try:
        response = requests.get(f"{API_URL}/health", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"  ✅ API funcionando")
            print(f"     Status: {data.get('status')}")
            print(f"     Timestamp: {data.get('timestamp')}")
            return True
        else:
            print(f"  ❌ API respondió con {response.status_code}")
            return False
    
    except requests.exceptions.ConnectionError:
        print(f"  ❌ No se pudo conectar a {API_URL}")
        return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_api_auth():
    """Verifica autenticación con la API."""
    print("\n🔑 Verificando autenticación...")
    
    try:
        # Sin API Key
        response = requests.get(f"{API_URL}/videos", timeout=10)
        
        if response.status_code == 401:
            print(f"  ✅ API requiere autenticación correctamente")
        else:
            print(f"  ⚠️  Respuesta inesperada sin API Key: {response.status_code}")
        
        # Con API Key
        headers = {"X-API-Key": API_KEY}
        response = requests.get(f"{API_URL}/videos", headers=headers, timeout=10)
        
        if response.status_code == 200:
            print(f"  ✅ API Key válida")
            data = response.json()
            print(f"     Total videos: {data.get('total', 0)}")
            return True
        elif response.status_code == 403:
            print(f"  ❌ API Key rechazada (403)")
            return False
        else:
            print(f"  ⚠️  Respuesta inesperada: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_telegram_token():
    """Verifica token de Telegram."""
    print("\n🤖 Verificando token de Telegram...")
    
    try:
        response = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getMe",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("ok"):
                bot_info = data.get("result", {})
                print(f"  ✅ Token válido")
                print(f"     Bot: @{bot_info.get('username')}")
                print(f"     Nombre: {bot_info.get('first_name')}")
                return True
            else:
                print(f"  ❌ Token inválido")
                return False
        else:
            print(f"  ❌ Respuesta inesperada: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_full_flow():
    """Simula un flujo completo de generación."""
    print("\n🎬 Simulando flujo completo...")
    
    try:
        # 1. Generar video
        print("  1️⃣ Generando video...")
        headers = {"X-API-Key": API_KEY}
        payload = {
            "mode": "nueva_historia",
            "prompt": "Test desde bot de Telegram",
            "language": "es",
            "duration": 15
        }
        
        response = requests.post(
            f"{API_URL}/videos/generate",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        if response.status_code != 202:
            print(f"     ❌ Error al generar: {response.status_code}")
            return False
        
        job_id = response.json().get("job_id")
        print(f"     ✅ Job creado: {job_id}")
        
        # 2. Consultar estado
        print("  2️⃣ Consultando estado...")
        response = requests.get(
            f"{API_URL}/videos/{job_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            status = response.json().get("status")
            print(f"     ✅ Estado: {status}")
            return True
        else:
            print(f"     ❌ Error al consultar: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def main():
    print("=" * 60)
    print("🧪 Test del Bot de Telegram - TikTok AI Kit")
    print("=" * 60)
    
    results = []
    
    # Tests
    results.append(("Variables de entorno", test_env_vars()))
    
    if results[-1][1]:  # Solo continuar si las variables están OK
        results.append(("API Health", test_api_health()))
        results.append(("API Auth", test_api_auth()))
        results.append(("Telegram Token", test_telegram_token()))
        
        if all(r[1] for r in results):
            results.append(("Flujo completo", test_full_flow()))
    
    # Resumen
    print("\n" + "=" * 60)
    print("📊 RESUMEN")
    print("=" * 60)
    
    for name, passed in results:
        emoji = "✅" if passed else "❌"
        print(f"{emoji} {name}")
    
    all_passed = all(r[1] for r in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ TODOS LOS TESTS PASARON")
        print("\n🚀 El bot está listo para usarse:")
        print("   python telegram_bot.py")
        sys.exit(0)
    else:
        print("❌ ALGUNOS TESTS FALLARON")
        print("\n🔧 Revisa la configuración antes de iniciar el bot.")
        sys.exit(1)


if __name__ == "__main__":
    main()
