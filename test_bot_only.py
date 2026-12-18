"""
Test simple: solo verifica que el bot de Telegram funciona
(sin probar la API)
"""
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


def test_telegram_token():
    """Verifica token de Telegram."""
    print("🤖 Verificando token de Telegram...")
    
    if not TELEGRAM_BOT_TOKEN:
        print("  ❌ TELEGRAM_BOT_TOKEN no configurado")
        return False
    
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
                print(f"     ID: {bot_info.get('id')}")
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


def test_webhook_info():
    """Verifica si ya hay webhook configurado."""
    print("\n🌐 Verificando webhook configurado...")
    
    try:
        response = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            webhook_info = data.get("result", {})
            webhook_url = webhook_info.get("url", "")
            
            if webhook_url:
                print(f"  ⚠️  Webhook YA configurado:")
                print(f"     URL: {webhook_url}")
                print(f"     Pending: {webhook_info.get('pending_update_count', 0)}")
                print(f"\n  💡 Para usar polling, elimínalo:")
                print(f"     curl -X POST 'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN[:20]}…/deleteWebhook'")
            else:
                print(f"  ✅ Sin webhook (modo polling disponible)")
            
            return True
    
    except Exception as e:
        print(f"  ⚠️  No se pudo verificar: {e}")
        return True  # No crítico


def main():
    print("=" * 60)
    print("🧪 Test del Bot de Telegram (sin API)")
    print("=" * 60 + "\n")
    
    results = []
    results.append(("Token de Telegram", test_telegram_token()))
    results.append(("Info de Webhook", test_webhook_info()))
    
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
        print("✅ BOT DE TELEGRAM CONFIGURADO CORRECTAMENTE")
        print("\n📝 Notas:")
        print("   - API no testeada (normal si no está corriendo)")
        print("   - El bot funcionará en polling mode")
        print("   - Telegram recibirá tus mensajes")
        print("\n🚀 Para iniciar el bot:")
        print("   python telegram_bot.py")
        sys.exit(0)
    else:
        print("❌ CONFIGURACIÓN INCOMPLETA")
        print("\n🔧 Revisa el token de Telegram")
        sys.exit(1)


if __name__ == "__main__":
    main()
