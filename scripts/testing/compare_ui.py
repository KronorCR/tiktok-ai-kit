"""
Comparar UI de Streamlit vs FastAPI usando Playwright
Captura screenshots del hero y paso 0 completo
"""
from playwright.sync_api import sync_playwright
import sys

def compare_uis():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        
        # ============ STREAMLIT (app_v2.py) ============
        print("\n=== CAPTURANDO STREAMLIT (app_v2.py) ===")
        page_streamlit = browser.new_page()
        
        try:
            page_streamlit.goto('http://localhost:8501', timeout=10000)
            page_streamlit.wait_for_load_state('networkidle', timeout=10000)
            page_streamlit.wait_for_timeout(2000)  # Esperar animaciones
            
            # Screenshot completo
            page_streamlit.screenshot(path='c:/ProyectoTikTok/compare_streamlit_full.png', full_page=True)
            print("✓ Streamlit full guardado")
            
            # Screenshot del hero (dentro del iframe)
            iframe = page_streamlit.frame_locator('iframe').first
            if iframe:
                hero = iframe.locator('section.hero, .hero').first
                if hero.is_visible():
                    hero.screenshot(path='c:/ProyectoTikTok/compare_streamlit_hero.png')
                    print("✓ Streamlit hero guardado")
            
            # Capturar errores de consola
            streamlit_errors = []
            page_streamlit.on("console", lambda msg: 
                streamlit_errors.append(f"[{msg.type}] {msg.text}") if msg.type in ['error', 'warning'] else None
            )
            
        except Exception as e:
            print(f"✗ Error capturando Streamlit: {e}")
        finally:
            page_streamlit.close()
        
        # ============ FASTAPI ============
        print("\n=== CAPTURANDO FASTAPI ===")
        page_fastapi = browser.new_page()
        
        fastapi_errors = []
        page_fastapi.on("console", lambda msg: 
            fastapi_errors.append(f"[{msg.type}] {msg.text}") if msg.type in ['error', 'warning'] else None
        )
        
        try:
            page_fastapi.goto('http://localhost:8000', timeout=10000)
            page_fastapi.wait_for_load_state('networkidle', timeout=10000)
            page_fastapi.wait_for_timeout(2000)  # Esperar animaciones
            
            # Screenshot completo
            page_fastapi.screenshot(path='c:/ProyectoTikTok/compare_fastapi_full.png', full_page=True)
            print("✓ FastAPI full guardado")
            
            # Screenshot del hero
            hero = page_fastapi.locator('.hero-inicio').first
            if hero.is_visible():
                hero.screenshot(path='c:/ProyectoTikTok/compare_fastapi_hero.png')
                print("✓ FastAPI hero guardado")
                
                # Verificar canvas de partículas
                canvas = hero.locator('canvas#hero-particles')
                if canvas.count() > 0:
                    print("✓ Canvas de partículas encontrado")
                    
                    # Ejecutar JavaScript para verificar animación
                    is_animating = page_fastapi.evaluate("""
                        () => {
                            const canvas = document.querySelector('.hero-inicio canvas#hero-particles');
                            if (!canvas) return false;
                            const ctx = canvas.getContext('2d');
                            return ctx !== null;
                        }
                    """)
                    print(f"✓ Canvas context: {is_animating}")
                else:
                    print("✗ Canvas de partículas NO encontrado")
            else:
                print("✗ Hero NO visible")
            
        except Exception as e:
            print(f"✗ Error capturando FastAPI: {e}")
        finally:
            page_fastapi.close()
        
        # ============ REPORTE ============
        print("\n=== ERRORES DE CONSOLA ===")
        
        if streamlit_errors:
            print("\nStreamlit:")
            for err in streamlit_errors[-5:]:  # Últimos 5
                print(f"  {err}")
        else:
            print("\nStreamlit: Sin errores")
        
        if fastapi_errors:
            print("\nFastAPI:")
            for err in fastapi_errors[-5:]:  # Últimos 5
                print(f"  {err}")
        else:
            print("\nFastAPI: Sin errores")
        
        print("\n=== SCREENSHOTS GUARDADOS ===")
        print("- compare_streamlit_full.png")
        print("- compare_streamlit_hero.png")
        print("- compare_fastapi_full.png")
        print("- compare_fastapi_hero.png")
        
        input("\nPresiona Enter para cerrar...")
        browser.close()

if __name__ == "__main__":
    compare_uis()
