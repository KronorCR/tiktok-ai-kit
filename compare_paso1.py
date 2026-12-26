"""
Comparar Paso 1 (Elegir Estilo) entre Streamlit y FastAPI
"""
from playwright.sync_api import sync_playwright
import time

def compare_paso1():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        
        # ============ STREAMLIT ============
        print("\n=== CAPTURANDO STREAMLIT PASO 1 ===")
        page_st = browser.new_page()
        
        try:
            page_st.goto('http://localhost:8501', timeout=15000)
            page_st.wait_for_load_state('networkidle', timeout=15000)
            
            # Navegar al Paso 1 (hacer clic en botón "Ir" del paso 1)
            # Primero verificar que cargue el Paso 0
            page_st.wait_for_selector('.hero-inicio', timeout=10000)
            print("✓ Paso 0 cargado en Streamlit")
            
            # Buscar y hacer clic en el botón de navegación del Paso 1
            # En Streamlit el botón está en las columnas superiores
            try:
                # Intentar con el botón de navegación
                nav_buttons = page_st.locator('button:has-text("Ir")').all()
                if len(nav_buttons) > 1:
                    nav_buttons[1].click()  # Segundo botón "Ir" = Paso 1
                    print("✓ Click en Paso 1 (Estilo)")
                    page_st.wait_for_timeout(2000)
                else:
                    print("⚠️ No se encontraron botones de navegación")
            except Exception as e:
                print(f"⚠️ No se pudo navegar al Paso 1: {e}")
            
            # Capturar screenshot
            page_st.screenshot(path='compare_paso1_streamlit.png', full_page=True)
            print("✓ Screenshot Streamlit guardado")
            
            # Analizar estructura
            intro = page_st.locator('text=/Explora el catálogo/').first
            if intro.is_visible():
                print("✓ Texto intro encontrado")
            
            # Contar tarjetas de estilo
            cards_st = page_st.locator('.stContainer, [data-testid="stContainer"]').count()
            print(f"  Contenedores encontrados: {cards_st}")
            
        except Exception as e:
            print(f"✗ Error Streamlit: {e}")
        finally:
            page_st.close()
        
        # ============ FASTAPI ============
        print("\n=== CAPTURANDO FASTAPI PASO 1 ===")
        page_fa = browser.new_page()
        
        try:
            page_fa.goto('http://localhost:8000', timeout=15000)
            page_fa.wait_for_load_state('networkidle', timeout=15000)
            page_fa.wait_for_timeout(2000)
            
            # Navegar al Paso 1 - hacer clic en el botón "Ir" del paso 1
            nav_buttons = page_fa.locator('.step-btn[data-paso="1"]').all()
            if nav_buttons:
                nav_buttons[0].click()
                print("✓ Click en Paso 1 (Estilo)")
                page_fa.wait_for_timeout(3000)
            
            # Capturar screenshot
            page_fa.screenshot(path='compare_paso1_fastapi.png', full_page=True)
            print("✓ Screenshot FastAPI guardado")
            
            # Analizar estructura
            intro_fa = page_fa.locator('text=/Explora el catálogo/').first
            if intro_fa.is_visible():
                print("✓ Texto intro encontrado")
            
            # Contar tarjetas de estilo
            cards_fa = page_fa.locator('.estilo-card').count()
            print(f"  Tarjetas de estilo: {cards_fa}")
            
            # Verificar categorías
            categorias = page_fa.locator('.categoria-titulo').all()
            print(f"  Categorías encontradas: {len(categorias)}")
            for cat in categorias[:5]:  # Primeras 5
                print(f"    - {cat.text_content()}")
            
            # Verificar encoding correcto
            texto_pagina = page_fa.content()
            if 'Película' in texto_pagina:
                print("✓ Encoding correcto: 'Película' encontrado")
            if 'PelÃ' in texto_pagina:
                print("✗ Encoding incorrecto: 'PelÃ' aún presente")
            
            # Verificar errores de consola
            errores = []
            page_fa.on("console", lambda msg: 
                errores.append(msg.text) if msg.type in ['error', 'warning'] else None
            )
            
            if errores:
                print(f"\n⚠️ Errores de consola: {len(errores)}")
                for err in errores[:3]:
                    print(f"  {err}")
            else:
                print("✓ Sin errores de consola")
            
        except Exception as e:
            print(f"✗ Error FastAPI: {e}")
        finally:
            page_fa.close()
        
        print("\n=== COMPARACIÓN COMPLETADA ===")
        print("Screenshots guardados:")
        print("  - compare_paso1_streamlit.png")
        print("  - compare_paso1_fastapi.png")
        
        input("\nPresiona Enter para cerrar el navegador...")
        browser.close()

if __name__ == "__main__":
    compare_paso1()
