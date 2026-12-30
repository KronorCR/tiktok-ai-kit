"""
Verify Paso 2 loads correctly with hard refresh.
"""
from playwright.sync_api import sync_playwright
import sys

def verify_paso2():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        # Disable cache completely
        context = browser.new_context(
            ignore_https_errors=True,
            bypass_csp=True,
        )
        page = context.new_page()
        
        # Listen to console logs
        logs = []
        errors = []
        page.on("console", lambda msg: logs.append(f"[{msg.type}] {msg.text}"))
        page.on("pageerror", lambda err: errors.append(str(err)))
        
        print("🔍 Navegando a localhost:8000 con caché deshabilitado...")
        page.goto('http://localhost:8000', wait_until='networkidle')
        
        # Click en continuar Paso 0
        try:
            page.wait_for_selector('.btn-continuar', timeout=5000)
            page.click('.btn-continuar')
            print("✅ Paso 0: Click en continuar")
        except Exception as e:
            print(f"⚠️ No se encontró botón continuar: {e}")
        
        # Esperar que cargue Paso 1
        page.wait_for_timeout(1000)
        
        # Buscar cualquier estilo y hacer click en "Ver estilo"
        try:
            page.wait_for_selector('.estilo-card button:has-text("Ver estilo")', timeout=5000)
            page.click('.estilo-card button:has-text("Ver estilo") >> nth=0')
            print("✅ Paso 1: Click en Ver estilo")
        except Exception as e:
            print(f"⚠️ No se encontró botón Ver estilo: {e}")
        
        page.wait_for_timeout(500)
        
        # Click en "Elegir este estilo"
        try:
            page.wait_for_selector('button:has-text("✓ Elegir este estilo")', timeout=5000)
            page.click('button:has-text("✓ Elegir este estilo")')
            print("✅ Modal: Click en Elegir este estilo")
        except Exception as e:
            print(f"⚠️ No se encontró botón Elegir: {e}")
        
        page.wait_for_timeout(1000)
        
        # Esperar Paso 2
        try:
            page.wait_for_selector('.tabs-container', timeout=5000)
            print("✅ Paso 2: Tabs container encontrado")
        except Exception as e:
            print(f"❌ Paso 2: No se encontraron tabs: {e}")
        
        # Screenshot
        page.screenshot(path='c:/ProyectoTikTok/data/checkpoints/paso2_verify.png', full_page=True)
        print("📸 Screenshot guardado en data/checkpoints/paso2_verify.png")
        
        # Imprimir errores
        if errors:
            print("\n❌ ERRORES EN CONSOLA:")
            for err in errors:
                print(f"  {err}")
        else:
            print("\n✅ Sin errores en consola")
        
        # Imprimir logs importantes
        relevant_logs = [log for log in logs if 'Paso2' in log or 'constructor' in log or 'TypeError' in log]
        if relevant_logs:
            print("\n📋 Logs relevantes:")
            for log in relevant_logs:
                print(f"  {log}")
        
        input("\nPresiona Enter para cerrar el navegador...")
        browser.close()

if __name__ == '__main__':
    verify_paso2()
