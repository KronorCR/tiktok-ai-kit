"""
Test específico de partículas en movimiento
Verifica que el canvas está animándose correctamente
"""
from playwright.sync_api import sync_playwright
import time

def test_particles():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        print("=== TESTING PARTÍCULAS EN FASTAPI ===\n")
        
        page.goto('http://localhost:8000')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(1000)
        
        # Verificar que el hero existe
        hero = page.locator('.hero-inicio').first
        if not hero.is_visible():
            print("✗ Hero NO visible")
            browser.close()
            return
        
        print("✓ Hero visible")
        
        # Verificar que el canvas existe
        canvas = page.locator('.hero-inicio canvas#hero-particles')
        canvas_count = canvas.count()
        print(f"✓ Canvas encontrados: {canvas_count}")
        
        if canvas_count == 0:
            print("✗ Canvas NO encontrado")
            browser.close()
            return
        
        # Verificar dimensiones del canvas
        canvas_info = page.evaluate("""
            () => {
                const canvas = document.querySelector('.hero-inicio canvas#hero-particles');
                if (!canvas) return null;
                return {
                    width: canvas.width,
                    height: canvas.height,
                    clientWidth: canvas.clientWidth,
                    clientHeight: canvas.clientHeight,
                    hasContext: canvas.getContext('2d') !== null
                };
            }
        """)
        
        if canvas_info:
            print(f"✓ Canvas width: {canvas_info['width']}px (client: {canvas_info['clientWidth']}px)")
            print(f"✓ Canvas height: {canvas_info['height']}px (client: {canvas_info['clientHeight']}px)")
            print(f"✓ Canvas 2D context: {canvas_info['hasContext']}")
        
        # Capturar varios frames para verificar animación
        print("\n=== CAPTURANDO FRAMES (verificar movimiento) ===")
        
        frames = []
        for i in range(3):
            page.wait_for_timeout(500)
            
            pixel_data = page.evaluate("""
                () => {
                    const canvas = document.querySelector('.hero-inicio canvas#hero-particles');
                    if (!canvas) return null;
                    const ctx = canvas.getContext('2d');
                    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                    
                    // Contar píxeles no transparentes
                    let count = 0;
                    for (let i = 3; i < imageData.data.length; i += 4) {
                        if (imageData.data[i] > 0) count++;
                    }
                    return count;
                }
            """)
            
            frames.append(pixel_data)
            print(f"Frame {i+1}: {pixel_data} píxeles dibujados")
        
        # Verificar que los frames son diferentes (hay movimiento)
        if frames[0] != frames[1] or frames[1] != frames[2]:
            print("\n✓ LAS PARTÍCULAS SE ESTÁN MOVIENDO (frames diferentes)")
        else:
            print("\n⚠ Las partículas NO se mueven (frames idénticos)")
        
        # Capturar screenshot del hero
        hero.screenshot(path='c:/ProyectoTikTok/test_particles_hero.png')
        print("\n✓ Screenshot guardado: test_particles_hero.png")
        
        # Verificar estilos CSS del mesh y glow
        styles = page.evaluate("""
            () => {
                const hero = document.querySelector('.hero-inicio');
                const before = window.getComputedStyle(hero, '::before');
                const after = window.getComputedStyle(hero, '::after');
                
                return {
                    mesh_animation: before.animation,
                    glow_background: after.background.substring(0, 100)
                };
            }
        """)
        
        print(f"\n=== ESTILOS CSS ===")
        print(f"Mesh animation: {styles['mesh_animation']}")
        print(f"Glow background: {styles['glow_background']}...")
        
        input("\nPresiona Enter para cerrar...")
        browser.close()

if __name__ == "__main__":
    test_particles()
