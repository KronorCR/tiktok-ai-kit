"""
Script para inspeccionar exactamente cómo se renderiza el UI en app_v2.py
"""
from playwright.sync_api import sync_playwright
import sys

def inspect_streamlit_ui():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        print("=== Navegando a Streamlit app_v2.py ===")
        page.goto('http://localhost:8501')
        page.wait_for_load_state('networkidle')
        
        # Esperar a que el contenido cargue
        page.wait_for_timeout(3000)
        
        # Capturar screenshot del hero
        print("\n=== Capturando hero section ===")
        hero = page.locator('.stIFrame, [data-testid="stIFrame"]').first
        if hero.is_visible():
            hero.screenshot(path='c:/ProyectoTikTok/streamlit_hero.png')
            print("✓ Hero guardado en streamlit_hero.png")
        
        # Capturar screenshot del banner de paso
        print("\n=== Capturando banner de paso ===")
        banner = page.locator('.k-banner').first
        if banner.is_visible():
            banner.screenshot(path='c:/ProyectoTikTok/streamlit_banner.png')
            print("✓ Banner guardado en streamlit_banner.png")
            
            # Leer HTML del banner
            banner_html = banner.inner_html()
            with open('c:/ProyectoTikTok/streamlit_banner.html', 'w', encoding='utf-8') as f:
                f.write(banner_html)
            print("✓ HTML del banner guardado en streamlit_banner.html")
        
        # Capturar screenshot completo del Paso 0
        print("\n=== Capturando Paso 0 completo ===")
        page.screenshot(path='c:/ProyectoTikTok/streamlit_paso0.png', full_page=True)
        print("✓ Paso 0 completo guardado en streamlit_paso0.png")
        
        input("\nPresiona Enter para cerrar...")
        browser.close()

if __name__ == "__main__":
    inspect_streamlit_ui()
