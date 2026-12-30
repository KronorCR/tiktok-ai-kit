"""
Test: Capturar errores de consola del navegador
"""
from playwright.sync_api import sync_playwright
import time

def test_capturar_errores():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        
        # Capturar errores de consola
        console_messages = []
        errors = []
        
        def handle_console(msg):
            console_messages.append(f"[{msg.type}] {msg.text}")
            print(f"CONSOLE [{msg.type}]: {msg.text}")
        
        def handle_pageerror(error):
            errors.append(str(error))
            print(f"ERROR: {error}")
        
        page.on("console", handle_console)
        page.on("pageerror", handle_pageerror)
        
        print("🌐 Navegando a http://localhost:8000...")
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        
        print(f"\n📊 Mensajes de consola capturados: {len(console_messages)}")
        print(f"❌ Errores JavaScript capturados: {len(errors)}")
        
        if errors:
            print("\n🚨 ERRORES ENCONTRADOS:")
            for i, error in enumerate(errors, 1):
                print(f"\n{i}. {error}")
        
        if any('error' in msg.lower() for msg in console_messages):
            print("\n⚠️ MENSAJES DE ERROR EN CONSOLA:")
            for msg in console_messages:
                if 'error' in msg.lower():
                    print(f"   {msg}")
        
        # Intentar hacer clic en el botón
        print("\n🔍 Buscando botón de enriquecimiento...")
        
        # Esperar y tomar screenshot
        time.sleep(3)
        page.screenshot(path='error_consola.png', full_page=True)
        
        print("\n✅ Screenshot guardado: error_consola.png")
        print("\n⏳ Manteniendo navegador abierto 10 segundos...")
        time.sleep(10)
        
        browser.close()

if __name__ == '__main__':
    test_capturar_errores()
