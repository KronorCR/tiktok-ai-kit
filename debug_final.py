from playwright.sync_api import sync_playwright
import json

evidencias = {
    "boton_encontrado": False,
    "boton_visible": False,
    "html_boton_antes": "",
    "html_boton_despues": "",
    "console_logs": [],
    "errores_js": [],
    "total_botones": 0,
    "otros_botones": []
}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    
    # Capturar logs y errores
    page.on("console", lambda msg: evidencias["console_logs"].append(f"[{msg.type()}] {msg.text()}"))
    page.on("pageerror", lambda err: evidencias["errores_js"].append(str(err)))
    
    try:
        page.goto("http://localhost:8000", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)
        
        # Buscar botón de enriquecimiento
        btn = page.query_selector("#btn-enriquecer")
        
        if btn:
            evidencias["boton_encontrado"] = True
            evidencias["boton_visible"] = btn.is_visible()
            evidencias["html_boton_antes"] = btn.inner_html()
            
            # Hacer clic
            btn.click()
            page.wait_for_timeout(500)
            
            evidencias["html_boton_despues"] = btn.inner_html()
        
        # Buscar TODOS los botones
        todos_btns = page.query_selector_all("button")
        evidencias["total_botones"] = len(todos_btns)
        
        for b in todos_btns[:10]:
            evidencias["otros_botones"].append({
                "id": b.get_attribute("id"),
                "text": b.inner_text()[:50]
            })
        
        # Screenshot
        page.screenshot(path="debug_evidencia.png", full_page=True)
        
    except Exception as e:
        evidencias["errores_js"].append(f"Exception: {str(e)}")
    
    finally:
        browser.close()

# Guardar evidencias
with open("EVIDENCIAS_DEBUG.json", "w", encoding="utf-8") as f:
    json.dump(evidencias, f, indent=2, ensure_ascii=False)

# Imprimir resumen
print("="*80)
print("🔍 DIAGNÓSTICO COMPLETADO")
print("="*80)
print(f"\n✅ Botón #btn-enriquecer encontrado: {evidencias['boton_encontrado']}")
if evidencias["boton_encontrado"]:
    print(f"✅ Botón visible: {evidencias['boton_visible']}")
    print(f"\n📄 HTML ANTES del clic:")
    print(f"   {evidencias['html_boton_antes'][:150]}...")
    print(f"\n📄 HTML DESPUÉS del clic:")
    print(f"   {evidencias['html_boton_despues'][:150]}...")
else:
    print(f"\n❌ Botón NO encontrado")
    print(f"📊 Total botones en página: {evidencias['total_botones']}")
    print(f"\n🔎 Primeros botones encontrados:")
    for b in evidencias["otros_botones"][:5]:
        print(f"   - id='{b['id']}' text='{b['text']}'")

print(f"\n📝 Console logs: {len(evidencias['console_logs'])} mensajes")
for log in evidencias["console_logs"][:10]:
    print(f"   {log}")

if evidencias["errores_js"]:
    print(f"\n❌ Errores JS: {len(evidencias['errores_js'])}")
    for err in evidencias["errores_js"]:
        print(f"   {err}")

print(f"\n📸 Screenshot: debug_evidencia.png")
print(f"📄 Evidencias: EVIDENCIAS_DEBUG.json")
print("="*80)
