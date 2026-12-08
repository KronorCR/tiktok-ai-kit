"""Run REAL completo por la UI: 9 pasos, sin mocks, LLM real (Groq/Gemini)."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from streamlit.testing.v1 import AppTest  # noqa: E402

IDEA = (
    "Una fresa detective investiga quién robó el último pastel de la oficina; "
    "su sospechoso principal es un brócoli con muy mala fama."
)


def estado(at, nota):
    proy = at.session_state["proyecto"]
    exc = list(at.exception)
    print(f"[{nota}] paso={proy.get('paso_actual')} completos={proy.get('pasos_completos')} exc={len(exc)}")
    for e in exc:
        print("  EXC:", e.value, getattr(e, "message", ""))
        raise SystemExit(1)
    return proy


t0 = time.time()
at = AppTest.from_file(str(ROOT / "src" / "app_v2.py"), default_timeout=600)
at.run()
proy = estado(at, "inicio")
sid = proy["session_id"]
print("session_id:", sid)

# ---- Paso 0: nueva historia con idea ----
at.text_area(key="paso0_idea_inicial").set_value(IDEA)
at.button(key="btn_modo_nueva_historia").click().run()
proy = estado(at, "paso0")
assert proy["paso_actual"] == "estilo", proy["paso_actual"]

# ---- Paso 1: elegir Fruta Disney (modal st.dialog no dirigible con AppTest:
# se fija por estado, igual que en el test del flujo) ----
import importlib

app_v2 = importlib.import_module("app_v2")
catalogo = app_v2.cargar_catalogo_estilos()
fruta = next(e for e in app_v2.aplanar_estilos_regulares(catalogo) if e["id"] == "fruta_disney")
proy = dict(at.session_state["proyecto"])
proy["estilo_id"] = "fruta_disney"
proy["estilo_data"] = fruta
app_v2.marcar_paso_completo(proy, "estilo")
proy["paso_actual"] = "historia"
at.session_state["proyecto"] = proy
at.run()
proy = estado(at, "paso1")
assert proy.get("estilo_id") == "fruta_disney", proy.get("estilo_id")
assert proy["paso_actual"] == "historia", proy["paso_actual"]

# ---- Paso 2: tab Ollama, generar 3 versiones desde idea (LLM REAL) ----
at.text_input(key="ollama_tesis_input").set_value(IDEA)
for intento in range(1, 6):
    if intento > 1:
        print("  esperando 30s antes de reintentar…")
        time.sleep(30)
    print(f"generando 3 versiones (real), intento {intento}…")
    at.button(key="btn_ollama_solo_idea").click().run()
    proy = estado(at, "paso2 generadas")
    versiones = proy.get("versiones_generadas") or []
    if len(versiones) == 3:
        break
    errs = [e.value for e in at.error]
    print("  errores UI:", errs[:2])
print("  versiones:", [v.get("titulo") for v in versiones])
assert len(versiones) == 3, len(versiones)

at.button(key="btn_elegir_version_1").click().run()
proy = estado(at, "paso2 elegida")
at.button(key="paso2_continuar").click().run()
proy = estado(at, "paso2->3")
assert proy["paso_actual"] == "desglose", proy["paso_actual"]
print("  elegida:", proy["version_elegida"].get("titulo"))

# ---- Paso 3: desglose (LLM REAL, auto al entrar) ----
print("generando desglose (real)…")
at.run()
proy = estado(at, "paso3")
scenes = (proy.get("breakdown") or {}).get("scenes") or []
print("  escenas:", len(scenes), "hook:", (proy.get("breakdown") or {}).get("selected_hook_id"))
assert scenes, "sin escenas"

hooks = [b for b in at.button if b.key and b.key.startswith(f"p3_btn_hook_{sid}_")]
assert hooks, "sin botones de hook"
hooks[0].click().run()
estado(at, "paso3 hook")
at.button(key=f"p3_btn_continuar_{sid}").click().run()
proy = estado(at, "paso3->4")
assert proy["paso_actual"] == "personajes", proy["paso_actual"]

# ---- Paso 4: personajes (LLM REAL, auto) ----
print("generando personajes (real)…")
at.run()
proy = estado(at, "paso4")
fichas = proy.get("personajes_borrador") or proy.get("personajes_completos") or []
print("  personajes:", [p.get("nombre") for p in fichas])
at.button(key=f"p4_btn_guardar_{sid}").click().run()
estado(at, "paso4 guardado")
at.button(key=f"p4_btn_continuar_{sid}").click().run()
proy = estado(at, "paso4->5")
assert proy["paso_actual"] == "escenarios", proy["paso_actual"]

# ---- Paso 5: escenarios (local) ----
at.run()
proy = estado(at, "paso5")
print("  escenarios:", [e.get("id") for e in (proy.get("escenarios_borrador") or [])])
at.button(key=f"p5_btn_guardar_{sid}").click().run()
estado(at, "paso5 guardado")
at.button(key=f"p5_btn_continuar_{sid}").click().run()
proy = estado(at, "paso5->6")
assert proy["paso_actual"] == "animacion", proy["paso_actual"]

# ---- Paso 6: animación (ensamblado + enriquecimiento LLM REAL) ----
print("ensamblando y enriqueciendo planos (real)…")
at.run()
proy = estado(at, "paso6")
planos = proy.get("planos_con_prompts") or []
print("  planos:", len(planos), "| 1o prompt:", (planos[0].get("prompt_completo") or "")[:90] if planos else "-")
at.button(key=f"p6_btn_continuar_{sid}").click().run()
proy = estado(at, "paso6->7")
assert proy["paso_actual"] == "titulo_portada", proy["paso_actual"]

# ---- Paso 7: títulos (LLM REAL) ----
print("generando títulos (real)…")
at.run()
proy = estado(at, "paso7")
titulos = [t for t in (proy.get("titulos_generados") or [])]
print("  titulos:", titulos if isinstance(titulos, list) and not isinstance(titulos, dict) else "ver keys")
at.button(key=f"p7_btn_titulo_{sid}_1").click().run()
estado(at, "paso7 elegido")
at.button(key=f"p7_btn_continuar_{sid}").click().run()
proy = estado(at, "paso7->8")
assert proy["paso_actual"] == "publicacion", proy["paso_actual"]

# ---- Paso 8: publicación ----
at.run()
estado(at, "paso8")
print("  titulo_elegido:", at.session_state["proyecto"].get("titulo_elegido"))
print("tabs:", len(at.tabs))

print(f"\nRUN REAL COMPLETO EN {time.time()-t0:.0f}s — sin excepciones")

# ---- Telemetría del run ----
tel = ROOT / "logs" / "llm_telemetry.jsonl"
if tel.is_file():
    lineas = [json.loads(l) for l in tel.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"\nTelemetría total: {len(lineas)} registros; últimos {min(8, len(lineas))}:")
    for r in lineas[-8:]:
        print("  ", {k: r.get(k) for k in ("ts", "step", "provider", "model", "tokens_in", "tokens_out", "validated", "error")})
