from playwright.sync_api import sync_playwright
import sys

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    # Capturar TODOS los console.log
    logs = []
    page.on("console", lambda msg: logs.append(f"[{msg.type()}] {msg.text()}"))
    
    # Capturar errores
    page.on("pageerror", lambda err: print(f"ERROR JS: {err}"))
    
    try:
        page.goto("http://localhost:8000", wait_until="networkidle", timeout=10000)
        print("✅ Página cargada")
    except Exception as e:
        print(f"❌ Error: {e}")
        browser.close()
        sys.exit(1)
    
    # Esperar 2 segundos
    page.wait_for_timeout(2000)
    
    # Buscar el botón
    btn = page.query_selector("#btn-enriquecer")
    
    if btn:
        print("✅ Botón encontrado en DOM")
        
        # Verificar si es visible
        visible = btn.is_visible()
        print(f"   Visible: {visible}")
        
        # Obtener HTML del botón
        html = btn.inner_html()
        print(f"   HTML: {html[:100]}...")
        
        # Hacer clic
        print("\n🖱️  Haciendo clic...")
        btn.click()
        
        # Esperar 500ms
        page.wait_for_timeout(500)
        
        # Verificar si cambió
        html_despues = btn.inner_html()
        print(f"   HTML después: {html_despues[:100]}...")
        
    else:
        print("❌ Botón NO encontrado en DOM")
        
        # Buscar TODOS los botones
        todos_btns = page.query_selector_all("button")
        print(f"\nTotal botones encontrados: {len(todos_btns)}")
        
        for i, b in enumerate(todos_btns[:5]):
            print(f"  Botón {i+1}: id='{b.get_attribute('id')}' text='{b.inner_text()[:30]}'")
    
    # Mostrar logs
    print(f"\n📝 Console logs ({len(logs)}):")
    for log in logs[:20]:
        print(f"  {log}")
    
    # Screenshot
    page.screenshot(path="debug_pagina_completa.png", full_page=True)
    print("\n📸 Screenshot: debug_pagina_completa.png")
    
    # Dejar abierto
    input("\nPresiona Enter para cerrar...")
    browser.close()
