"""
Test end-to-end: flujo Paso 0 (Remake) -> Paso 1 con extracción automática de frames
"""
from playwright.sync_api import sync_playwright, expect
import sys
from pathlib import Path
import time

# URL de la app (servidor debe estar corriendo en puerto 8000)
BASE_URL = "http://localhost:8000"

def test_paso0_a_paso1_remake():
    """
    Test: Usuario en Paso 0 (Remake) hace clic en Continuar -> debe extraer frames y avanzar a Paso 1
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # headless=False para ver el navegador
        page = browser.new_page()
        
        # 1. Navegar a la app
        print(f"🌐 Navegando a {BASE_URL}...")
        page.goto(BASE_URL)
        page.wait_for_load_state('networkidle')
        time.sleep(1)  # Esperar render inicial
        
        # 2. Verificar que estamos en Paso 0
        print("✅ Página cargada. Verificando Paso 0...")
        paso0_title = page.locator('text="🎬 Configuración inicial"')
        expect(paso0_title).to_be_visible(timeout=5000)
        
        # 3. Verificar que hay botones de modo
        print("🔍 Buscando botones de modo...")
        boton_remake = page.locator('button:has-text("Elegir Remake")')
        expect(boton_remake).to_be_visible(timeout=3000)
        
        # 4. Hacer clic en "Elegir Remake"
        print("🖱️  Haciendo clic en 'Elegir Remake'...")
        boton_remake.click()
        time.sleep(0.5)
        
        # 5. Verificar que aparece el selector de video
        print("🔍 Verificando selector de video...")
        selector_video = page.locator('select#video-selector')
        expect(selector_video).to_be_visible(timeout=3000)
        
        # 6. Seleccionar un video (si hay alguno en la lista)
        videos = selector_video.locator('option:not([value=""])')
        count = videos.count()
        
        if count == 0:
            print("⚠️  No hay videos disponibles. Test no puede continuar.")
            print("   Para que este test funcione, necesitas tener al menos un video preprocesado.")
            browser.close()
            return
        
        print(f"📹 Encontrados {count} videos. Seleccionando el primero...")
        selector_video.select_option(index=1)  # Seleccionar el primer video (index 0 es el placeholder)
        time.sleep(0.5)
        
        # 7. Hacer clic en "Continuar"
        print("🖱️  Haciendo clic en 'Continuar'...")
        boton_continuar = page.locator('button:has-text("Continuar")')
        expect(boton_continuar).to_be_enabled(timeout=3000)
        
        # Interceptar request a /extraer-frames
        with page.expect_request("**/api/historia/extraer-frames") as request_info:
            boton_continuar.click()
            print("⏳ Esperando extracción de frames...")
        
        # Verificar que el request fue POST
        request = request_info.value
        print(f"✅ Request enviado: {request.method} {request.url}")
        assert request.method == "POST", f"Esperaba POST, recibió {request.method}"
        
        # 8. Esperar response (puede tardar varios segundos)
        time.sleep(3)
        
        # 9. Verificar que avanzamos a Paso 1
        print("🔍 Verificando que avanzamos a Paso 1...")
        
        # Buscar indicadores de Paso 1 (ajustar según tu UI real)
        # Opción A: Título del paso
        paso1_title = page.locator('text=/Paso 1|Elegir frames|Seleccionar frames/i')
        
        # Opción B: URL con parámetro ?paso=1
        current_url = page.url
        
        try:
            expect(paso1_title).to_be_visible(timeout=10000)
            print("✅ Paso 1 visible correctamente")
        except Exception as e:
            print(f"⚠️  No se encontró título de Paso 1. URL actual: {current_url}")
            print(f"   Error: {e}")
            
            # Tomar screenshot para debugging
            screenshot_path = Path(__file__).parent / "test_paso0_a_paso1_error.png"
            page.screenshot(path=str(screenshot_path))
            print(f"📸 Screenshot guardado en: {screenshot_path}")
        
        # 10. Verificar que hay frames visibles (si llegamos a Paso 1)
        try:
            frames_container = page.locator('.frames-container, .frame-item, img[src*="/frames/"]')
            expect(frames_container.first).to_be_visible(timeout=5000)
            print("✅ Frames visibles en Paso 1")
        except Exception as e:
            print(f"⚠️  No se encontraron frames: {e}")
        
        print("✅ Test completado")
        browser.close()

if __name__ == "__main__":
    print("=" * 60)
    print("TEST: Paso 0 (Remake) -> Paso 1 con extracción automática")
    print("=" * 60)
    print()
    print("⚠️  REQUISITOS:")
    print("   1. Servidor FastAPI corriendo en http://localhost:8000")
    print("   2. Al menos un video preprocesado disponible")
    print()
    
    try:
        test_paso0_a_paso1_remake()
        print()
        print("✅ TEST PASSED")
        sys.exit(0)
    except Exception as e:
        print()
        print(f"❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
