# -*- coding: utf-8 -*-
"""
Test de Feedback Visual Inmediato
==================================

Verifica que el botón de enriquecimiento muestre feedback visual (spinner)
INMEDIATAMENTE al hacer clic, ANTES de cualquier validación de datos.

Este test verifica la corrección del bug donde el feedback aparecía solo
si la validación pasaba. Ahora debe aparecer SIEMPRE, incluso si faltan datos.
"""
from playwright.sync_api import sync_playwright, expect
import time
import sys

def test_feedback_inmediato_sin_datos():
    """
    Caso crítico: hacer clic en el botón cuando NO hay datos.
    
    Comportamiento esperado:
    1. Botón cambia INMEDIATAMENTE a estado "loading" con spinner
    2. Texto del botón cambia a "Verificando datos..."
    3. aria-busy="true" se establece
    4. Botón se deshabilita (disabled=true)
    5. LUEGO (opcional) aparece mensaje de error y botón se restaura
    
    Comportamiento INCORRECTO (bug anterior):
    - Botón no cambiaba de estado
    - Aparecía error directamente sin feedback visual
    """
    print("🧪 Test: Feedback visual inmediato (sin datos)\n")
    
    with sync_playwright() as p:
        # Lanzar navegador en modo headless
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # 1. Ir a la página principal
        print("1️⃣  Navegando a http://localhost:8000...")
        page.goto('http://localhost:8000', wait_until='networkidle')
        time.sleep(1)
        
        # 2. Capturar console.log y console.error
        console_logs = []
        page.on('console', lambda msg: console_logs.append(f"{msg.type()}: {msg.text()}"))
        
        # 3. Verificar que estamos en Paso 0 (SIN datos)
        print("2️⃣  Verificando que NO hay datos (Paso 0 o sin proyecto)...")
        
        # Verificar que el título existe (página cargada)
        expect(page.locator('h1, h2').first).to_be_visible(timeout=5000)
        
        # 4. Buscar el botón de enriquecimiento
        print("3️⃣  Buscando botón de enriquecimiento...")
        
        # El botón podría no estar visible en Paso 0, necesitamos navegar a Paso 2
        # Pero para el test crítico, vamos a verificar si está visible
        btn_selector = '#btn-enriquecer'
        
        try:
            btn = page.locator(btn_selector)
            
            if not btn.is_visible(timeout=2000):
                print("   ⚠️  Botón no visible (normal en Paso 0)")
                print("   ℹ️  Intentando navegar a Paso 2...")
                
                # Buscar botón "Elegir Nueva historia" o "Historia"
                historia_btn = page.get_by_text("Historia", exact=False).first
                if historia_btn.is_visible(timeout=2000):
                    historia_btn.click()
                    page.wait_for_load_state('networkidle')
                    time.sleep(1)
                else:
                    print("   ❌ No se pudo navegar a Paso 2")
                    print("   ℹ️  Test requiere navegación manual al componente")
                    browser.close()
                    return False
        
        except Exception as e:
            print(f"   ❌ Error buscando botón: {e}")
            browser.close()
            return False
        
        # 5. Verificar estado inicial del botón
        print("4️⃣  Verificando estado inicial del botón...")
        
        btn = page.locator(btn_selector)
        
        # Estado inicial debe ser: habilitado, sin spinner, sin aria-busy
        initial_disabled = btn.get_attribute('disabled')
        initial_aria_busy = btn.get_attribute('aria-busy')
        initial_has_spinner = btn.locator('.spinner').count() > 0
        
        print(f"   - disabled: {initial_disabled}")
        print(f"   - aria-busy: {initial_aria_busy}")
        print(f"   - tiene spinner: {initial_has_spinner}")
        
        if initial_disabled or initial_aria_busy == 'true' or initial_has_spinner:
            print("   ⚠️  Botón ya está en estado loading (inesperado)")
        
        # 6. HACER CLIC EN EL BOTÓN
        print("\n5️⃣  🖱️  HACIENDO CLIC EN EL BOTÓN...\n")
        
        btn.click()
        
        # 7. Verificar feedback INMEDIATO (< 100ms)
        print("6️⃣  Verificando feedback visual INMEDIATO...")
        
        # Esperar MUY poco tiempo (100ms) y verificar cambios
        time.sleep(0.1)
        
        # Capturar screenshot INMEDIATAMENTE después del clic
        page.screenshot(path='test_feedback_inmediato_despues_clic.png', full_page=True)
        print("   📸 Screenshot guardado: test_feedback_inmediato_despues_clic.png")
        
        # Verificar cambios INMEDIATOS
        after_disabled = btn.get_attribute('disabled')
        after_aria_busy = btn.get_attribute('aria-busy')
        after_has_spinner = btn.locator('.spinner').count() > 0
        after_text = btn.inner_text()
        
        print(f"\n   📊 Estado del botón después del clic (<100ms):")
        print(f"   - disabled: {after_disabled}")
        print(f"   - aria-busy: {after_aria_busy}")
        print(f"   - tiene spinner: {after_has_spinner}")
        print(f"   - texto: '{after_text}'")
        
        # 8. Validar que el feedback apareció
        success = True
        errors = []
        
        if not after_disabled:
            errors.append("❌ Botón NO fue deshabilitado")
            success = False
        else:
            print("   ✅ Botón deshabilitado correctamente")
        
        if after_aria_busy != 'true':
            errors.append("❌ aria-busy NO se estableció en 'true'")
            success = False
        else:
            print("   ✅ aria-busy='true' establecido")
        
        if not after_has_spinner:
            errors.append("❌ Spinner NO apareció")
            success = False
        else:
            print("   ✅ Spinner apareció")
        
        if 'verificando' not in after_text.lower() and 'enriquec' not in after_text.lower():
            errors.append(f"❌ Texto del botón no cambió (actual: '{after_text}')")
            success = False
        else:
            print(f"   ✅ Texto del botón cambió: '{after_text}'")
        
        # 9. Mostrar logs de consola
        print(f"\n7️⃣  Logs de consola ({len(console_logs)} mensajes):")
        for log in console_logs[-10:]:  # Últimos 10 logs
            print(f"   {log}")
        
        # 10. Resultado final
        print("\n" + "="*60)
        if success:
            print("✅ TEST PASADO: Feedback visual apareció INMEDIATAMENTE")
            print("="*60)
        else:
            print("❌ TEST FALLIDO:")
            for error in errors:
                print(f"   {error}")
            print("="*60)
        
        browser.close()
        return success

if __name__ == '__main__':
    # Ejecutar test
    resultado = test_feedback_inmediato_sin_datos()
    
    # Salir con código apropiado
    sys.exit(0 if resultado else 1)
