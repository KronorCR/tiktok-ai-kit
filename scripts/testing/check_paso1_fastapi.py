"""
Verificación rápida del Paso 1 en FastAPI
"""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    
    # Capturar errores de consola
    errors = []
    page.on("console", lambda msg: 
        errors.append(f"[{msg.type}] {msg.text}") if msg.type in ['error', 'warning'] else None
    )
    
    # Navegar a FastAPI
    page.goto('http://localhost:8000', timeout=15000)
    page.wait_for_load_state('networkidle', timeout=15000)
    page.wait_for_timeout(2000)
    
    # Click en Paso 1
    btn = page.locator('.step-btn[data-paso="1"]').first
    if btn:
        btn.click()
        print("✓ Click en Paso 1")
        page.wait_for_timeout(3000)
    
    # Verificar elementos clave
    checks = {
        'intro': page.locator('text=/Explora el catálogo/').is_visible(),
        'categorias': page.locator('.categoria-titulo').count(),
        'tarjetas': page.locator('.estilo-card').count(),
        'custom': page.locator('text=/Tu propio estilo/').is_visible(),
    }
    
    print("\n=== VERIFICACIÓN PASO 1 FASTAPI ===")
    print(f"✓ Texto intro visible: {checks['intro']}")
    print(f"✓ Categorías encontradas: {checks['categorias']}")
    print(f"✓ Tarjetas de estilo: {checks['tarjetas']}")
    print(f"✓ Tarjeta custom visible: {checks['custom']}")
    
    # Verificar encoding
    content = page.content()
    if 'Película' in content:
        print("✓ Encoding correcto: 'Película' encontrado")
    if 'PelÃ' in content or 'ÃƒÂ' in content:
        print("✗ Encoding incorrecto detectado")
    
    # Errores de consola
    if errors:
        print(f"\n⚠️ {len(errors)} errores/warnings:")
        for err in errors[:5]:
            print(f"  {err}")
    else:
        print("\n✓ Sin errores de consola")
    
    # Screenshot
    page.screenshot(path='paso1_fastapi_check.png', full_page=True)
    print("\n✓ Screenshot: paso1_fastapi_check.png")
    
    browser.close()
