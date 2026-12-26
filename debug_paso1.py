"""
Script de debugging para diagnosticar error en Paso 1
Captura: console logs, network requests, DOM state
"""
from playwright.sync_api import sync_playwright
import json

def debug_paso1():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Visible para debug
        page = browser.new_page()
        
        # Capturar console logs
        console_logs = []
        page.on("console", lambda msg: console_logs.append({
            "type": msg.type,
            "text": msg.text
        }))
        
        # Capturar errores de red
        network_errors = []
        page.on("requestfailed", lambda request: network_errors.append({
            "url": request.url,
            "method": request.method,
            "failure": request.failure
        }))
        
        # Capturar respuestas de API
        api_responses = []
        def handle_response(response):
            if "/api/" in response.url:
                api_responses.append({
                    "url": response.url,
                    "status": response.status,
                    "content_type": response.headers.get("content-type", ""),
                    "body_preview": response.text()[:200] if response.ok else f"Error {response.status}"
                })
        page.on("response", handle_response)
        
        print("=== NAVEGANDO A http://localhost:8000 ===")
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        
        print("\n=== CONSOLE LOGS INICIALES ===")
        for log in console_logs:
            print(f"[{log['type']}] {log['text']}")
        
        # Intentar navegar a Paso 1
        print("\n=== INTENTANDO NAVEGAR A PASO 1 ===")
        try:
            # Buscar botón de Paso 1 (puede ser "Elegir estilo" o similar)
            page.wait_for_selector('text=Paso 1', timeout=5000)
            page.click('text=Paso 1')
            page.wait_for_timeout(2000)  # Esperar carga
            
            print("\n=== CONSOLE LOGS DESPUÉS DE PASO 1 ===")
            for log in console_logs[-10:]:  # Últimos 10 logs
                print(f"[{log['type']}] {log['text']}")
            
            print("\n=== API RESPONSES ===")
            for resp in api_responses:
                print(f"{resp['status']} {resp['url']}")
                print(f"  Content-Type: {resp['content_type']}")
                print(f"  Body: {resp['body_preview']}\n")
            
            print("\n=== NETWORK ERRORS ===")
            for err in network_errors:
                print(f"{err['method']} {err['url']}")
                print(f"  Failure: {err['failure']}\n")
            
            # Capturar screenshot
            page.screenshot(path='c:/ProyectoTikTok/debug_paso1.png', full_page=True)
            print("\n✓ Screenshot guardado en debug_paso1.png")
            
        except Exception as e:
            print(f"\n✗ ERROR: {e}")
            print("\n=== TODOS LOS CONSOLE LOGS ===")
            for log in console_logs:
                print(f"[{log['type']}] {log['text']}")
        
        input("\nPresiona Enter para cerrar el navegador...")
        browser.close()

if __name__ == "__main__":
    debug_paso1()
