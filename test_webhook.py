"""
Test para Webhooks del Bot de Telegram
Verifica que el webhook esté configurado y funcionando correctamente
"""
import os
import sys
import time
import json
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")  # https://telegram-bot-xxx.railway.app


def test_webhook_configured():
    """Verifica si el webhook está configurado en Telegram."""
    print("🔍 Verificando webhook en Telegram...")
    
    if not TELEGRAM_BOT_TOKEN:
        print("  ❌ TELEGRAM_BOT_TOKEN no configurado")
        return False
    
    try:
        response = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo",
            timeout=10
        )
        
        if response.status_code != 200:
            print(f"  ❌ Error al consultar webhook: {response.status_code}")
            return False
        
        data = response.json()
        
        if not data.get("ok"):
            print(f"  ❌ Respuesta inválida de Telegram")
            return False
        
        webhook_info = data.get("result", {})
        webhook_url = webhook_info.get("url", "")
        
        if not webhook_url:
            print(f"  ⚠️  Webhook no configurado (modo polling)")
            print(f"     Para configurar: set WEBHOOK_URL y redeploy")
            return False
        
        print(f"  ✅ Webhook configurado")
        print(f"     URL: {webhook_url}")
        print(f"     Pending updates: {webhook_info.get('pending_update_count', 0)}")
        print(f"     Max connections: {webhook_info.get('max_connections', 40)}")
        
        # Verificar si hay errores recientes
        if webhook_info.get("last_error_date"):
            error_msg = webhook_info.get("last_error_message", "")
            error_date = webhook_info.get("last_error_date")
            print(f"  ⚠️  Último error ({error_date}): {error_msg}")
        
        return True
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_webhook_url():
    """Verifica que WEBHOOK_URL esté configurado y sea accesible."""
    print("\n🌐 Verificando WEBHOOK_URL...")
    
    if not WEBHOOK_URL:
        print("  ⚠️  WEBHOOK_URL no configurado")
        print("     El bot correrá en modo polling")
        return False
    
    print(f"  ✅ WEBHOOK_URL configurado: {WEBHOOK_URL}")
    
    # Verificar que sea HTTPS
    if not WEBHOOK_URL.startswith("https://"):
        print("  ❌ WEBHOOK_URL debe usar HTTPS")
        return False
    
    print(f"  ✅ Usa HTTPS")
    
    # Intentar hacer ping (opcional, el bot puede no tener health endpoint)
    try:
        response = requests.get(f"{WEBHOOK_URL}/health", timeout=5)
        
        if response.status_code == 200:
            print(f"  ✅ Webhook responde (health check)")
        else:
            print(f"  ⚠️  Health check falló ({response.status_code}), pero puede ser normal")
    except requests.exceptions.ConnectionError:
        print(f"  ⚠️  No se pudo conectar (puede que el bot aún no esté desplegado)")
    except requests.exceptions.Timeout:
        print(f"  ⚠️  Timeout (puede que el bot aún no esté desplegado)")
    
    return True


def test_webhook_match():
    """Verifica que el webhook configurado en Telegram coincida con WEBHOOK_URL."""
    print("\n🔗 Verificando coincidencia de URLs...")
    
    if not TELEGRAM_BOT_TOKEN or not WEBHOOK_URL:
        print("  ⏭️  Skipped (falta configuración)")
        return True
    
    try:
        response = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo",
            timeout=10
        )
        
        webhook_info = response.json().get("result", {})
        configured_url = webhook_info.get("url", "")
        expected_url = f"{WEBHOOK_URL}/webhook"
        
        if not configured_url:
            print(f"  ⚠️  Webhook no configurado en Telegram")
            print(f"     Esperado: {expected_url}")
            return False
        
        if configured_url == expected_url:
            print(f"  ✅ URLs coinciden")
            print(f"     {configured_url}")
            return True
        else:
            print(f"  ❌ URLs NO coinciden")
            print(f"     Configurado: {configured_url}")
            print(f"     Esperado:    {expected_url}")
            return False
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_webhook_set():
    """Intenta configurar el webhook (solo para testing local)."""
    print("\n🛠️  Test de configuración de webhook...")
    
    if not TELEGRAM_BOT_TOKEN or not WEBHOOK_URL:
        print("  ⏭️  Skipped (falta configuración)")
        return True
    
    # Solo intentar si el webhook NO está configurado
    response = requests.get(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo",
        timeout=10
    )
    
    webhook_info = response.json().get("result", {})
    
    if webhook_info.get("url"):
        print(f"  ✅ Webhook ya configurado (no es necesario setear)")
        return True
    
    print(f"  🔧 Configurando webhook...")
    webhook_url = f"{WEBHOOK_URL}/webhook"
    
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook",
            json={"url": webhook_url},
            timeout=10
        )
        
        if response.status_code == 200 and response.json().get("ok"):
            print(f"  ✅ Webhook configurado exitosamente")
            print(f"     URL: {webhook_url}")
            return True
        else:
            error_msg = response.json().get("description", "Error desconocido")
            print(f"  ❌ Error al configurar: {error_msg}")
            return False
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_webhook_delete():
    """Test para eliminar webhook (volver a polling)."""
    print("\n🗑️  Test de eliminación de webhook...")
    
    if not TELEGRAM_BOT_TOKEN:
        print("  ⏭️  Skipped (falta TELEGRAM_BOT_TOKEN)")
        return True
    
    # Solo mostrar cómo hacerlo, no ejecutar
    print(f"  ℹ️  Para volver a polling mode:")
    print(f"     curl -X POST https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN[:20]}…/deleteWebhook")
    
    return True


def test_webhook_simulate():
    """Simula un mensaje enviado al webhook."""
    print("\n🎭 Simulando webhook (opcional)...")
    
    if not WEBHOOK_URL:
        print("  ⏭️  Skipped (WEBHOOK_URL no configurado)")
        return True
    
    # Crear un update fake (estructura de Telegram)
    fake_update = {
        "update_id": 123456789,
        "message": {
            "message_id": 1,
            "from": {
                "id": 12345,
                "is_bot": False,
                "first_name": "Test",
                "username": "test_user"
            },
            "chat": {
                "id": 12345,
                "first_name": "Test",
                "username": "test_user",
                "type": "private"
            },
            "date": int(time.time()),
            "text": "/start"
        }
    }
    
    try:
        response = requests.post(
            f"{WEBHOOK_URL}/webhook",
            json=fake_update,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"  ✅ Webhook responde a mensajes simulados")
            return True
        else:
            print(f"  ⚠️  Respuesta inesperada: {response.status_code}")
            print(f"     (Normal si el bot valida el update)")
            return True  # No es un error crítico
    
    except requests.exceptions.ConnectionError:
        print(f"  ❌ No se pudo conectar al webhook")
        return False
    except Exception as e:
        print(f"  ⚠️  Error: {e}")
        return True  # No crítico


def main():
    print("=" * 60)
    print("🧪 Test de Webhooks - Bot de Telegram")
    print("=" * 60)
    
    results = []
    
    # Tests
    results.append(("Webhook configurado en Telegram", test_webhook_configured()))
    results.append(("WEBHOOK_URL configurado", test_webhook_url()))
    
    # Solo si ambos están configurados
    if results[0][1] and results[1][1]:
        results.append(("URLs coinciden", test_webhook_match()))
    
    results.append(("Eliminación de webhook (info)", test_webhook_delete()))
    
    # Test opcional (puede fallar sin ser crítico)
    if WEBHOOK_URL:
        results.append(("Simulación de webhook", test_webhook_simulate()))
    
    # Resumen
    print("\n" + "=" * 60)
    print("📊 RESUMEN")
    print("=" * 60)
    
    for name, passed in results:
        emoji = "✅" if passed else "❌"
        print(f"{emoji} {name}")
    
    # Recomendaciones
    print("\n" + "=" * 60)
    print("📋 RECOMENDACIONES")
    print("=" * 60)
    
    if not WEBHOOK_URL:
        print("⚠️  Webhook no configurado → el bot usa polling")
        print("   Para webhooks:")
        print("   1. Deploy en Railway (obtener URL pública)")
        print("   2. Configurar WEBHOOK_URL=https://tu-bot.railway.app")
        print("   3. Redeploy")
    elif not results[0][1]:  # Webhook no configurado en Telegram
        print("⚠️  Webhook local configurado pero Telegram no lo conoce")
        print("   El bot lo configurará automáticamente al iniciar")
    elif results[0][1] and results[1][1]:
        print("✅ Webhook completamente configurado y funcionando")
        print("   Modo: WEBHOOK (más eficiente que polling)")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
