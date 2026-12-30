"""
Test: Componente Enriquecimiento Visual - Navegación completa
Navega hasta Paso 2 (Remake) y verifica el botón de enriquecimiento
"""
from playwright.sync_api import sync_playwright
import time

def test_enriquecimiento_navegacion():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        print("📱 1. Navegando a http://localhost:8000...")
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        
        print("📸 Screenshot: Inicio")
        page.screenshot(path='nav_1_inicio.png', full_page=True)
        
        # Ver qué hay en la página
        print("\n🔍 Inspeccionando página inicial...")
        titulo = page.locator('h1, h2').first
        if titulo.is_visible():
            print(f"   Título: {titulo.text_content()}")
        
        # Buscar botones de modo en Paso 0
        print("\n📱 2. Buscando botones de modo...")
        
        # Intentar encontrar botón "Elegir Remake"
        try:
            # Opción 1: Por texto exacto
            boton_remake = page.get_by_text('Elegir Remake', exact=False)
            
            if boton_remake.count() > 0:
                print(f"   ✅ Encontrado 'Elegir Remake' ({boton_remake.count()} coincidencias)")
                print("   Haciendo clic...")
                boton_remake.first.click()
                time.sleep(2)
                
                print("📸 Screenshot: Después de elegir Remake")
                page.screenshot(path='nav_2_modo_remake.png', full_page=True)
            else:
                print("   ❌ No se encontró 'Elegir Remake'")
                print("   Botones disponibles:")
                botones = page.locator('button').all()
                for i, btn in enumerate(botones[:10]):
                    texto = btn.text_content()
                    if texto:
                        print(f"      [{i}] {texto[:50]}")
                
        except Exception as e:
            print(f"   ❌ Error buscando Remake: {e}")
        
        # Esperar y buscar el componente de enriquecimiento
        print("\n📱 3. Buscando componente de enriquecimiento...")
        time.sleep(2)
        
        # Buscar el título del componente
        titulo_enriq = page.get_by_text('Enriquecimiento Visual', exact=False)
        
        if titulo_enriq.count() > 0:
            print("✅ Componente de enriquecimiento encontrado!")
            
            print("📸 Screenshot: Componente visible")
            page.screenshot(path='nav_3_componente_visible.png', full_page=True)
            
            # Buscar el botón
            print("\n🔍 4. Buscando botón de enriquecer...")
            boton_enriq = page.get_by_role('button').filter(has_text='Enriquecer ficha')
            
            if boton_enriq.count() > 0:
                print(f"✅ Botón encontrado! ({boton_enriq.count()} coincidencias)")
                
                # Scroll al botón
                boton_enriq.first.scroll_into_view_if_needed()
                time.sleep(1)
                
                print("\n📊 Estado ANTES del clic:")
                print(f"   - Visible: {boton_enriq.first.is_visible()}")
                print(f"   - Habilitado: {boton_enriq.first.is_enabled()}")
                print(f"   - Texto: {boton_enriq.first.text_content()}")
                
                print("📸 Screenshot: Antes del clic")
                page.screenshot(path='nav_4_antes_clic.png', full_page=True)
                
                # CLIC
                print("\n🖱️  5. HACIENDO CLIC...")
                boton_enriq.first.click()
                time.sleep(0.5)  # Esperar feedback inmediato
                
                print("📸 Screenshot: Inmediatamente después del clic")
                page.screenshot(path='nav_5_despues_clic_inmediato.png', full_page=True)
                
                # Verificar cambios visuales
                print("\n🔍 6. Verificando cambios visuales...")
                
                # Buscar spinner
                spinner = page.locator('.spinner').first
                print(f"   - Spinner visible: {spinner.is_visible()}")
                
                # Verificar botón
                print(f"   - Botón deshabilitado: {boton_enriq.first.is_disabled()}")
                
                aria_busy = boton_enriq.first.get_attribute('aria-busy')
                print(f"   - aria-busy: {aria_busy}")
                
                class_list = boton_enriq.first.get_attribute('class')
                print(f"   - Clases: {class_list}")
                
                has_loading = 'loading' in (class_list or '')
                print(f"   - Tiene clase 'loading': {has_loading}")
                
                # Resumen
                print("\n" + "="*50)
                print("📊 RESUMEN DE LA PRUEBA")
                print("="*50)
                
                if spinner.is_visible():
                    print("✅ Spinner visible")
                else:
                    print("❌ Spinner NO visible")
                
                if boton_enriq.first.is_disabled():
                    print("✅ Botón deshabilitado")
                else:
                    print("❌ Botón NO deshabilitado")
                
                if aria_busy == 'true':
                    print("✅ aria-busy='true'")
                else:
                    print(f"❌ aria-busy='{aria_busy}'")
                
                if has_loading:
                    print("✅ Clase 'loading' aplicada")
                else:
                    print("❌ Clase 'loading' NO aplicada")
                
                # Esperar progreso
                time.sleep(3)
                print("\n📸 Screenshot: Después de 3 segundos")
                page.screenshot(path='nav_6_progreso.png', full_page=True)
                
            else:
                print("❌ Botón de enriquecer NO encontrado")
                print("\n   Todos los botones:")
                for btn in page.locator('button').all()[:15]:
                    print(f"      - {btn.text_content()[:60]}")
        else:
            print("❌ Componente de enriquecimiento NO encontrado")
            print("   Puede que falte navegar a Paso 2 o elegir un video")
        
        # Mantener navegador abierto
        print("\n⏳ Manteniendo navegador abierto 10 segundos...")
        time.sleep(10)
        
        browser.close()
        print("\n✅ Test completado!")

if __name__ == '__main__':
    test_enriquecimiento_navegacion()
