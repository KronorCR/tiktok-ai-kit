# -*- coding: utf-8 -*-
"""
DIAGNÓSTICO COMPLETO DEL BOTÓN DE ENRIQUECIMIENTO
=================================================

Este script hace un diagnóstico sistemático de TODOS los problemas:
1. Verifica que el archivo JS fue cargado por el servidor
2. Captura screenshot del botón ANTES del clic
3. Captura screenshot DURANTE el clic (spinner)
4. Captura screenshot DESPUÉS (con error o éxito)
5. Extrae todos los estilos CSS aplicados al botón
6. Verifica colores, tamaños, opacidad
7. Captura todos los console.log
8. Genera reporte HTML con todas las evidencias
"""
from playwright.sync_api import sync_playwright
import time
import json
from pathlib import Path

def diagnosticar_boton_completo():
    print("="*80)
    print("🔍 DIAGNÓSTICO COMPLETO: Botón de Enriquecimiento Visual")
    print("="*80)
    
    evidencias = {
        "screenshots": [],
        "estilos_css": {},
        "console_logs": [],
        "archivos_cargados": [],
        "errores": []
    }
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # NO headless para ver
        context = browser.new_context()
        page = context.new_page()
        
        # Capturar console
        def on_console(msg):
            log = f"[{msg.type()}] {msg.text()}"
            evidencias["console_logs"].append(log)
            print(f"   📝 {log}")
        
        page.on('console', on_console)
        
        # Capturar errores de red
        def on_response(response):
            if response.status >= 400:
                evidencias["errores"].append(f"HTTP {response.status}: {response.url}")
        
        page.on('response', on_response)
        
        # 1. NAVEGACIÓN
        print("\n📍 FASE 1: Navegación")
        print("-" * 80)
        try:
            page.goto('http://localhost:8000', wait_until='networkidle', timeout=15000)
            print("   ✅ Página cargada")
            time.sleep(2)
        except Exception as e:
            print(f"   ❌ Error navegación: {e}")
            evidencias["errores"].append(f"Navegación falló: {e}")
            browser.close()
            return evidencias
        
        # Screenshot inicial
        page.screenshot(path='diagnostico_1_pagina_inicial.png', full_page=True)
        evidencias["screenshots"].append("diagnostico_1_pagina_inicial.png")
        print("   📸 Screenshot: diagnostico_1_pagina_inicial.png")
        
        # 2. VERIFICAR ARCHIVOS CARGADOS
        print("\n📂 FASE 2: Archivos JS/CSS cargados")
        print("-" * 80)
        
        # Verificar que enriquecimiento-visual.js fue cargado
        js_cargado = page.evaluate("""
            () => {
                const scripts = Array.from(document.querySelectorAll('script[src]'));
                return scripts.map(s => s.src).filter(src => src.includes('enriquecimiento'));
            }
        """)
        
        print(f"   📦 Scripts enriquecimiento: {js_cargado}")
        evidencias["archivos_cargados"].extend(js_cargado)
        
        # Verificar que CSS fue cargado
        css_cargado = page.evaluate("""
            () => {
                const links = Array.from(document.querySelectorAll('link[rel="stylesheet"]'));
                return links.map(l => l.href).filter(href => href.includes('enriquecimiento'));
            }
        """)
        
        print(f("   🎨 CSS enriquecimiento: {css_cargado}")
        evidencias["archivos_cargados"].extend(css_cargado)
        
        # 3. BUSCAR EL BOTÓN
        print("\n🔎 FASE 3: Buscar botón de enriquecimiento")
        print("-" * 80)
        
        btn_selector = '#btn-enriquecer'
        try:
            btn = page.locator(btn_selector)
            
            if not btn.is_visible(timeout=3000):
                print("   ⚠️  Botón NO visible en página inicial")
                print("   🔄 Intentando navegar a Paso 2...")
                
                # Buscar enlace/botón a Historia
                try:
                    historia_link = page.get_by_text("Historia", exact=False).first
                    if historia_link.is_visible(timeout=2000):
                        historia_link.click()
                        page.wait_for_load_state('networkidle')
                        time.sleep(2)
                        print("   ✅ Navegado a Paso 2")
                        
                        page.screenshot(path='diagnostico_2_paso2.png', full_page=True)
                        evidencias["screenshots"].append("diagnostico_2_paso2.png")
                    else:
                        print("   ❌ No se encontró enlace a Historia")
                        evidencias["errores"].append("No se pudo navegar a Paso 2")
                except Exception as nav_err:
                    print(f"   ❌ Error navegando: {nav_err}")
                    evidencias["errores"].append(f"Error navegación Paso 2: {nav_err}")
            
            # Verificar de nuevo
            if not btn.is_visible(timeout=2000):
                print("   ❌ Botón AÚN NO visible después de intentar navegar")
                print("   ℹ️  Generando reporte con evidencias parciales...")
                browser.close()
                return evidencias
            
            print("   ✅ Botón encontrado y visible")
            
        except Exception as e:
            print(f"   ❌ Error buscando botón: {e}")
            evidencias["errores"].append(f"Error buscando botón: {e}")
            browser.close()
            return evidencias
        
        # 4. CAPTURAR ESTILOS DEL BOTÓN (ESTADO INICIAL)
        print("\n🎨 FASE 4: Capturar estilos CSS del botón (inicial)")
        print("-" * 80)
        
        estilos_iniciales = page.evaluate(f"""
            () => {{
                const btn = document.querySelector('{btn_selector}');
                if (!btn) return null;
                
                const computed = window.getComputedStyle(btn);
                return {{
                    // Colores
                    color: computed.color,
                    backgroundColor: computed.backgroundColor,
                    backgroundImage: computed.backgroundImage,
                    
                    // Tamaño
                    width: computed.width,
                    height: computed.height,
                    padding: computed.padding,
                    
                    // Estados
                    opacity: computed.opacity,
                    cursor: computed.cursor,
                    
                    // Transform y shadow
                    transform: computed.transform,
                    boxShadow: computed.boxShadow,
                    
                    // Contenido
                    innerHTML: btn.innerHTML,
                    disabled: btn.disabled,
                    ariaB usy: btn.getAttribute('aria-busy'),
                    classList: Array.from(btn.classList)
                }};
            }}
        """)
        
        if estilos_iniciales:
            evidencias["estilos_css"]["inicial"] = estilos_iniciales
            print("   📊 Estilos iniciales:")
            print(f"      - Color: {estilos_iniciales.get('color')}")
            print(f"      - Background: {estilos_iniciales.get('backgroundColor')}")
            print(f"      - Background Image: {estilos_iniciales.get('backgroundImage')[:50]}...")
            print(f"      - Tamaño: {estilos_iniciales.get('width')} x {estilos_iniciales.get('height')}")
            print(f"      - Opacity: {estilos_iniciales.get('opacity')}")
            print(f"      - Disabled: {estilos_iniciales.get('disabled')}")
            print(f"      - Classes: {estilos_iniciales.get('classList')}")
        
        # Screenshot del botón inicial
        btn.screenshot(path='diagnostico_3_boton_inicial.png')
        evidencias["screenshots"].append("diagnostico_3_boton_inicial.png")
        print("   📸 Screenshot: diagnostico_3_boton_inicial.png")
        
        # 5. HACER CLIC Y CAPTURAR FEEDBACK INMEDIATO
        print("\n🖱️  FASE 5: Hacer clic y capturar feedback (< 100ms)")
        print("-" * 80)
        
        btn.click()
        print("   ✅ Clic ejecutado")
        
        # Esperar MUY poco (100ms) y capturar estado
        time.sleep(0.1)
        
        estilos_durante = page.evaluate(f"""
            () => {{
                const btn = document.querySelector('{btn_selector}');
                if (!btn) return null;
                
                const computed = window.getComputedStyle(btn);
                const hasSpinner = btn.querySelector('.spinner') !== null;
                
                return {{
                    color: computed.color,
                    backgroundColor: computed.backgroundColor,
                    backgroundImage: computed.backgroundImage,
                    opacity: computed.opacity,
                    cursor: computed.cursor,
                    innerHTML: btn.innerHTML,
                    disabled: btn.disabled,
                    ariaBusy: btn.getAttribute('aria-busy'),
                    classList: Array.from(btn.classList),
                    hasSpinner: hasSpinner
                }};
            }}
        """)
        
        if estilos_durante:
            evidencias["estilos_css"]["durante_clic"] = estilos_durante
            print("   📊 Estilos DURANTE clic (<100ms):")
            print(f"      - Color: {estilos_durante.get('color')}")
            print(f"      - Background: {estilos_durante.get('backgroundColor')}")
            print(f"      - Opacity: {estilos_durante.get('opacity')}")
            print(f"      - Disabled: {estilos_durante.get('disabled')}")
            print(f"      - aria-busy: {estilos_durante.get('ariaBusy')}")
            print(f"      - Classes: {estilos_durante.get('classList')}")
            print(f"      - Tiene spinner: {estilos_durante.get('hasSpinner')}")
        
        # Screenshot DURANTE
        page.screenshot(path='diagnostico_4_durante_clic.png', full_page=True)
        btn.screenshot(path='diagnostico_5_boton_durante_clic.png')
        evidencias["screenshots"].extend([
            "diagnostico_4_durante_clic.png",
            "diagnostico_5_boton_durante_clic.png"
        ])
        print("   📸 Screenshots: diagnostico_4_durante_clic.png, diagnostico_5_boton_durante_clic.png")
        
        # 6. ESPERAR Y CAPTURAR ESTADO FINAL
        print("\n⏱️  FASE 6: Esperar y capturar estado final")
        print("-" * 80)
        
        time.sleep(2)
        
        estilos_final = page.evaluate(f"""
            () => {{
                const btn = document.querySelector('{btn_selector}');
                if (!btn) return null;
                
                const computed = window.getComputedStyle(btn);
                return {{
                    innerHTML: btn.innerHTML,
                    disabled: btn.disabled,
                    ariaBusy: btn.getAttribute('aria-busy'),
                    classList: Array.from(btn.classList)
                }};
            }}
        """)
        
        if estilos_final:
            evidencias["estilos_css"]["final"] = estilos_final
            print(f"   📊 Estado final:")
            print(f"      - Disabled: {estilos_final.get('disabled')}")
            print(f"      - aria-busy: {estilos_final.get('ariaBusy')}")
            print(f"      - Classes: {estilos_final.get('classList')}")
        
        page.screenshot(path='diagnostico_6_estado_final.png', full_page=True)
        evidencias["screenshots"].append("diagnostico_6_estado_final.png")
        print("   📸 Screenshot: diagnostico_6_estado_final.png")
        
        # 7. GENERAR REPORTE
        print("\n📄 FASE 7: Generando reporte HTML")
        print("-" * 80)
        
        # Mantener navegador abierto para inspección manual
        print("\n⏸️  Navegador ABIERTO para inspección manual")
        print("   Presiona Enter para cerrar...")
        input()
        
        browser.close()
    
    return evidencias

def generar_reporte_html(evidencias):
    """Generar reporte HTML con todas las evidencias"""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Diagnóstico Botón Enriquecimiento</title>
        <style>
            body {{ font-family: 'Segoe UI', sans-serif; padding: 2rem; max-width: 1200px; margin: 0 auto; }}
            h1 {{ color: #667eea; }}
            h2 {{ color: #764ba2; margin-top: 2rem; }}
            .error {{ background: #ffebee; border-left: 4px solid #f44336; padding: 1rem; margin: 1rem 0; }}
            .success {{ background: #e8f5e9; border-left: 4px solid #4caf50; padding: 1rem; margin: 1rem 0; }}
            .info {{ background: #e3f2fd; border-left: 4px solid #2196f3; padding: 1rem; margin: 1rem 0; }}
            pre {{ background: #f5f5f5; padding: 1rem; border-radius: 4px; overflow-x: auto; }}
            .screenshot {{ max-width: 100%; border: 1px solid #ddd; margin: 1rem 0; }}
            table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; }}
            th, td {{ padding: 0.75rem; text-align: left; border-bottom: 1px solid #ddd; }}
            th {{ background: #f5f5f5; font-weight: 600; }}
        </style>
    </head>
    <body>
        <h1>🔍 Diagnóstico Completo: Botón de Enriquecimiento Visual</h1>
        
        <h2>📋 Resumen</h2>
        <div class="info">
            <p><strong>Screenshots capturados:</strong> {len(evidencias['screenshots'])}</p>
            <p><strong>Console logs:</strong> {len(evidencias['console_logs'])}</p>
            <p><strong>Errores detectados:</strong> {len(evidencias['errores'])}</p>
        </div>
        
        {f'''
        <h2>❌ Errores Detectados</h2>
        <div class="error">
            <ul>
                {''.join(f'<li>{err}</li>' for err in evidencias['errores'])}
            </ul>
        </div>
        ''' if evidencias['errores'] else ''}
        
        <h2>📂 Archivos Cargados</h2>
        <pre>{json.dumps(evidencias['archivos_cargados'], indent=2)}</pre>
        
        <h2>🎨 Estilos CSS del Botón</h2>
        
        <h3>Estado Inicial</h3>
        <pre>{json.dumps(evidencias['estilos_css'].get('inicial', {}), indent=2)}</pre>
        
        <h3>Durante Clic (< 100ms)</h3>
        <pre>{json.dumps(evidencias['estilos_css'].get('durante_clic', {}), indent=2)}</pre>
        
        <h3>Estado Final</h3>
        <pre>{json.dumps(evidencias['estilos_css'].get('final', {}), indent=2)}</pre>
        
        <h2>📸 Screenshots</h2>
        {' '.join(f'<h3>{img}</h3><img src="{img}" class="screenshot">' for img in evidencias['screenshots'])}
        
        <h2>📝 Console Logs</h2>
        <pre>{chr(10).join(evidencias['console_logs'])}</pre>
    </body>
    </html>
    """
    
    with open('DIAGNOSTICO_BOTON_ENRIQUECIMIENTO.html', 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"   ✅ Reporte generado: DIAGNOSTICO_BOTON_ENRIQUECIMIENTO.html")

if __name__ == '__main__':
    evidencias = diagnosticar_boton_completo()
    generar_reporte_html(evidencias)
    
    print("\n" + "="*80)
    print("✅ DIAGNÓSTICO COMPLETADO")
    print("="*80)
    print("\n📄 Revisa el reporte: DIAGNOSTICO_BOTON_ENRIQUECIMIENTO.html")
    print("📸 Screenshots guardados en el directorio actual")
