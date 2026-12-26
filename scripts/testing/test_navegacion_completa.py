"""
Test Playwright: Navegación completa Paso 0 → Paso 4
Verifica que el flujo de navegación funciona correctamente con validaciones
"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

# Agregar src/ al path para importar constantes si es necesario
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))


def test_navegacion_paso_0_a_4():
    """
    Test navegación desde Paso 0 (Inicio) hasta Paso 4 (Personajes)
    
    Verifica:
    1. Paso 0: Modal Nueva Historia se muestra, se puede elegir modo
    2. Paso 1: Se puede elegir estilo
    3. Paso 2: Se pueden generar versiones y elegir una
    4. Paso 3: Se puede generar desglose
    5. Paso 4: Se renderiza correctamente (fix principal)
    """
    
    with sync_playwright() as p:
        # Iniciar navegador en modo headless
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # Configurar timeout más largo para operaciones LLM
        page.set_default_timeout(60000)  # 60 segundos
        
        print("\n🧪 Test: Navegación Paso 0 → Paso 4")
        print("=" * 50)
        
        try:
            # --- PASO 0: Inicio ---
            print("\n📍 Paso 0: Inicio")
            page.goto('http://localhost:8000')
            page.wait_for_load_state('networkidle')
            
            # Verificar que estamos en Paso 0
            expect(page.locator('#paso0-contenido')).to_be_visible()
            print("  ✓ Paso 0 visible")
            
            # Buscar modal Nueva Historia
            modal_nueva = page.locator('.modo-card').filter(has_text='Nueva historia')
            expect(modal_nueva).to_be_visible()
            print("  ✓ Modal 'Nueva historia' encontrado")
            
            # Escribir idea en textarea
            textarea = modal_nueva.locator('textarea.idea-textarea')
            expect(textarea).to_be_visible()
            textarea.fill("Un delfín que aprende a volar fuera del agua")
            print("  ✓ Idea escrita en textarea")
            
            # Elegir modo Nueva Historia
            btn_elegir = modal_nueva.locator('button.btn-elegir').filter(has_text='Elegir Nueva historia')
            expect(btn_elegir).to_be_enabled()
            btn_elegir.click()
            page.wait_for_timeout(1000)  # Esperar procesamiento
            print("  ✓ Modo 'Nueva historia' elegido")
            
            # Verificar botón Continuar habilitado
            btn_continuar = page.locator('button.btn-continuar').filter(has_text='Continuar al Paso 1')
            expect(btn_continuar).to_be_enabled()
            print("  ✓ Botón 'Continuar' habilitado")
            
            # Avanzar a Paso 1
            btn_continuar.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(1000)
            
            # --- PASO 1: Estilo ---
            print("\n📍 Paso 1: Estilo")
            expect(page.locator('#paso1-contenido')).to_be_visible()
            print("  ✓ Paso 1 visible")
            
            # Elegir primer estilo regular
            btn_ver_estilo = page.locator('button.btn-ver-estilo').first
            expect(btn_ver_estilo).to_be_visible()
            btn_ver_estilo.click()
            page.wait_for_timeout(500)
            print("  ✓ Modal estilo abierto")
            
            # Elegir estilo en modal
            btn_elegir_modal = page.locator('#modal-elegir')
            expect(btn_elegir_modal).to_be_visible()
            btn_elegir_modal.click()
            page.wait_for_timeout(1000)
            print("  ✓ Estilo elegido")
            
            # Verificar botón Continuar a Paso 2 habilitado
            btn_continuar_p1 = page.locator('button.btn-continuar').filter(has_text='Continuar a Paso 2')
            expect(btn_continuar_p1).to_be_enabled()
            print("  ✓ Botón 'Continuar a Paso 2' habilitado")
            
            # Avanzar a Paso 2
            btn_continuar_p1.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(1000)
            
            # --- PASO 2: Historia ---
            print("\n📍 Paso 2: Historia")
            expect(page.locator('#paso2-contenido')).to_be_visible()
            print("  ✓ Paso 2 visible")
            
            # Esperar a que se generen versiones automáticamente
            # Verificar que hay al menos 1 tarjeta de versión
            page.wait_for_selector('.version-card', timeout=30000)
            versiones = page.locator('.version-card').all()
            assert len(versiones) > 0, "No se generaron versiones"
            print(f"  ✓ {len(versiones)} versión(es) generada(s)")
            
            # Elegir primera versión
            btn_elegir_v1 = page.locator('.version-card').first.locator('button').filter(has_text='Elegir')
            expect(btn_elegir_v1).to_be_visible()
            btn_elegir_v1.click()
            page.wait_for_timeout(1000)
            print("  ✓ Versión elegida")
            
            # Verificar botón Continuar a Paso 3 habilitado
            btn_continuar_p2 = page.locator('button.btn-continuar').filter(has_text='Continuar a Paso 3')
            expect(btn_continuar_p2).to_be_enabled()
            print("  ✓ Botón 'Continuar a Paso 3' habilitado")
            
            # Avanzar a Paso 3
            btn_continuar_p2.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(1000)
            
            # --- PASO 3: Desglose ---
            print("\n📍 Paso 3: Desglose")
            expect(page.locator('#paso3-contenido')).to_be_visible()
            print("  ✓ Paso 3 visible")
            
            # Esperar a que se genere desglose automáticamente
            page.wait_for_selector('.escena-card', timeout=30000)
            escenas = page.locator('.escena-card').all()
            assert len(escenas) > 0, "No se generó desglose"
            print(f"  ✓ {len(escenas)} escena(s) en desglose")
            
            # Verificar botón Continuar a Paso 4 visible y habilitado (FIX PRINCIPAL)
            btn_continuar_p3 = page.locator('button.btn-continuar').filter(has_text='Continuar a Paso 4')
            expect(btn_continuar_p3).to_be_visible()
            expect(btn_continuar_p3).to_be_enabled()
            print("  ✓ Botón 'Continuar a Paso 4' visible y habilitado")
            
            # Avanzar a Paso 4 (crítico: verifica que app.js instancia correctamente)
            btn_continuar_p3.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(2000)  # Dar tiempo extra para instanciación
            
            # --- PASO 4: Personajes (FIX PRINCIPAL) ---
            print("\n📍 Paso 4: Personajes")
            
            # Verificar que Paso 4 se renderizó correctamente
            paso4_contenido = page.locator('#paso4-contenido')
            expect(paso4_contenido).to_be_visible()
            print("  ✓ Paso 4 visible (contenedor)")
            
            # Verificar que el contenido interno del paso se renderizó
            # (esto falla si Paso4Personajes no se instanció correctamente)
            heading_paso4 = page.locator('#paso4-contenido h2').filter(has_text='Paso 4')
            expect(heading_paso4).to_be_visible()
            print("  ✓ Paso 4 renderizado correctamente (heading encontrado)")
            
            # Verificar que hay botón "Generar Personajes" o similar
            # (depende de la implementación actual de paso4-personajes.js)
            btn_generar = page.locator('button').filter(has_text='Generar')
            if btn_generar.count() > 0:
                print("  ✓ Botón 'Generar' encontrado en Paso 4")
            
            print("\n" + "=" * 50)
            print("✅ Test COMPLETADO: Navegación Paso 0 → 4 exitosa")
            print("=" * 50)
            
        except Exception as e:
            print(f"\n❌ Test FALLÓ: {e}")
            # Capturar screenshot para debugging
            screenshot_path = Path(__file__).parent / 'test_navegacion_error.png'
            page.screenshot(path=str(screenshot_path), full_page=True)
            print(f"📸 Screenshot guardado en: {screenshot_path}")
            raise
        
        finally:
            browser.close()


if __name__ == '__main__':
    # El servidor debe estar corriendo en http://localhost:8000
    print("ℹ️  Usando servidor FastAPI en http://localhost:8000")
    print("   Si no está corriendo, el test fallará.")
    print()
    
    test_navegacion_paso_0_a_4()
