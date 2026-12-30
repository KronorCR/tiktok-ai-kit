"""
Test: Componente Enriquecimiento Visual
Verifica feedback visual y funcionalidad del botón
"""
from playwright.sync_api import sync_playwright, expect
import time

def test_enriquecimiento_visual():
    with sync_playwright() as p:
        # Lanzar navegador
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        print("📱 Navegando a http://localhost:8000...")
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        
        # Tomar screenshot inicial
        print("📸 Capturando screenshot inicial...")
        page.screenshot(path='test_enriquecimiento_1_inicio.png', full_page=True)
        
        # Buscar el botón de enriquecimiento
        print("\n🔍 Buscando botón de enriquecimiento...")
        
        # Esperar a que cargue el componente
        try:
            # Buscar por texto del botón
            boton = page.get_by_role('button', name='Enriquecer ficha con análisis visual')
            
            if boton.is_visible():
                print("✅ Botón encontrado!")
                
                # Verificar estado inicial
                print("\n📊 Estado inicial del botón:")
                print(f"   - Visible: {boton.is_visible()}")
                print(f"   - Habilitado: {boton.is_enabled()}")
                print(f"   - Texto: {boton.text_content()}")
                
                # Capturar antes del clic
                page.screenshot(path='test_enriquecimiento_2_antes_clic.png', full_page=True)
                
                # Hacer clic
                print("\n🖱️  Haciendo clic en el botón...")
                boton.click()
                
                # Esperar 1 segundo para ver el cambio
                time.sleep(1)
                
                # Capturar después del clic
                print("📸 Capturando screenshot después del clic...")
                page.screenshot(path='test_enriquecimiento_3_despues_clic.png', full_page=True)
                
                # Verificar cambios visuales
                print("\n🔍 Verificando cambios visuales...")
                
                # Buscar spinner
                spinner = page.locator('.spinner').first
                if spinner.is_visible():
                    print("✅ Spinner visible")
                else:
                    print("❌ Spinner NO visible")
                
                # Verificar si el botón está deshabilitado
                if boton.is_disabled():
                    print("✅ Botón deshabilitado (previene clics múltiples)")
                else:
                    print("❌ Botón NO está deshabilitado")
                
                # Verificar aria-busy
                aria_busy = boton.get_attribute('aria-busy')
                if aria_busy == 'true':
                    print("✅ aria-busy='true' (accesibilidad)")
                else:
                    print(f"❌ aria-busy='{aria_busy}' (esperado: 'true')")
                
                # Verificar clase loading
                class_list = boton.get_attribute('class')
                if 'loading' in class_list:
                    print("✅ Clase 'loading' aplicada")
                else:
                    print(f"❌ Clase 'loading' NO aplicada (clases: {class_list})")
                
                # Esperar unos segundos más
                print("\n⏳ Esperando 3 segundos para ver progreso...")
                time.sleep(3)
                
                # Captura final
                page.screenshot(path='test_enriquecimiento_4_progreso.png', full_page=True)
                
                print("\n✅ Test completado!")
                print("📁 Screenshots guardados:")
                print("   - test_enriquecimiento_1_inicio.png")
                print("   - test_enriquecimiento_2_antes_clic.png")
                print("   - test_enriquecimiento_3_despues_clic.png")
                print("   - test_enriquecimiento_4_progreso.png")
                
            else:
                print("❌ Botón NO visible")
                print("   HTML de la página:")
                print(page.content())
                
        except Exception as e:
            print(f"❌ Error: {e}")
            print("\n📸 Capturando screenshot del error...")
            page.screenshot(path='test_enriquecimiento_error.png', full_page=True)
        
        # Mantener navegador abierto 5 segundos
        print("\n⏳ Manteniendo navegador abierto 5 segundos...")
        time.sleep(5)
        
        browser.close()

if __name__ == '__main__':
    test_enriquecimiento_visual()
