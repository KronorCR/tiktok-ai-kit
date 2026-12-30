"""
Enriquecimiento visual de la ficha maestra para cualquier video.

Entradas: el video + la ficha (JSON, aunque venga en un .txt).
Los frames se sacan del propio video según los tiempos de cada plano.

Dentro del programa (misma firma que la función anterior):
    from llm.enriquecimiento_portable import enriquecer_ficha_con_frames

Desde la consola:
    python src/llm/enriquecimiento_portable.py --video v.mp4 --ficha f.txt --solo-frames carpeta
    python src/llm/enriquecimiento_portable.py --video v.mp4 --ficha f.txt --salida ficha_final.json
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
from copy import deepcopy
from pathlib import Path

logger = logging.getLogger(__name__)

FFMPEG = os.getenv("FFMPEG_BIN", "ffmpeg")
FFPROBE = os.getenv("FFPROBE_BIN", "ffprobe")
FRAMES_POR_ENTIDAD = 3
PERSONAJES_POR_LLAMADA = 2
ESCENARIOS_POR_LLAMADA = 4
TOLERANCIA_S = 3.0
PAUSA_REINTENTO_S = 20
PROTEGIDOS = {"id", "nombre", "rol", "arquetipo", "tipo", "ubicacion", "looks",
              "planos_en_que_aparece"}
HEX = re.compile(r"^#[0-9A-F]{6}$")


# --------------------------------------------------------------------------- ficha y tiempos

def cargar_ficha(ruta) -> dict:
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    i, f = texto.find("{"), texto.rfind("}")
    if i < 0 or f < i:
        raise ValueError(f"No hay un JSON en {ruta}")
    return json.loads(texto[i:f + 1])


def segundos(valor) -> float:
    if isinstance(valor, (int, float)):
        return float(valor)
    total = 0.0
    for parte in str(valor).strip().split(":"):
        total = total * 60 + float(parte)
    return total


def duracion_video(video: Path) -> float:
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError(f"ffprobe no pudo leer el video: {r.stderr.strip()[-300:]}")
    return float(r.stdout.strip())


def validar(ficha: dict, duracion: float) -> None:
    errores = []
    planos = ficha.get("planos") or []
    if not planos:
        errores.append("la ficha no tiene 'planos'")
    if not ficha.get("personajes") and not ficha.get("escenarios"):
        errores.append("la ficha no tiene personajes ni escenarios")
    for grupo in ("personajes", "escenarios"):
        for n, e in enumerate(ficha.get(grupo) or []):
            if not e.get("id"):
                errores.append(f"{grupo}[{n}] sin 'id'")
    fin_max = 0.0
    for n, p in enumerate(planos):
        try:
            ini, fin = segundos(p["inicio"]), segundos(p["fin"])
            if fin <= ini:
                errores.append(f"plano {p.get('plano_id', n)}: fin <= inicio")
            fin_max = max(fin_max, fin)
        except (KeyError, ValueError):
            errores.append(f"plano {p.get('plano_id', n)}: 'inicio'/'fin' faltan o son inválidos")
    if not errores and abs(fin_max - duracion) > TOLERANCIA_S:
        errores.append(f"los planos terminan en {fin_max:.1f}s y el video dura {duracion:.1f}s; "
                       "la ficha no corresponde a este video o sus tiempos están mal")
    if errores:
        raise ValueError("Ficha inválida:\n- " + "\n- ".join(errores))


# --------------------------------------------------------------------------- selección de frames

def planos_de(entidad: dict, tipo: str, planos: list) -> list:
    eid = entidad["id"]
    if tipo == "personajes":
        hallados = [p for p in planos if eid in (p.get("personajes_en_plano") or [])]
        declarados = [n for look in entidad.get("looks") or []
                      for n in look.get("planos_en_que_aparece") or []]
    else:
        hallados = [p for p in planos if p.get("escenario_id") == eid]
        declarados = entidad.get("planos_en_que_aparece") or []
    return hallados or [p for p in planos if p.get("plano_id") in declarados]


def instantes(entidad: dict, tipo: str, planos: list, duracion: float) -> list:
    """Lista de (segundo, plano). Prefiere planos con menos personajes y más largos."""
    propios = planos_de(entidad, tipo, planos)

    def orden(p):
        largo = segundos(p["fin"]) - segundos(p["inicio"])
        cuantos = len(p.get("personajes_en_plano") or [])
        # planos de menos de 1 s al final: suelen ser transiciones
        return (largo < 1.0, cuantos, -largo)

    propios = sorted(propios, key=orden)
    salida = []
    for fraccion in (0.5, 0.25, 0.75):
        for p in propios:
            if len(salida) >= FRAMES_POR_ENTIDAD:
                return salida
            ini, fin = segundos(p["inicio"]), segundos(p["fin"])
            t = min(ini + (fin - ini) * fraccion, max(duracion - 0.2, 0))
            salida.append((round(t, 3), p))
    return salida


def extraer_frame(video: Path, t: float, destino: Path) -> None:
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}",
                        "-i", str(video), "-frames:v", "1", "-vf", "scale='min(720,iw)':-2",
                        "-q:v", "3", str(destino)],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0 or not destino.is_file():
        raise ValueError(f"ffmpeg no pudo sacar el frame en {t}s: {r.stderr.strip()[-300:]}")


def preparar_frames(ficha: dict, video: Path, carpeta: Path, duracion: float) -> dict:
    """{(tipo, id): [(ruta, segundo, plano)]}"""
    resultado = {}
    for tipo in ("personajes", "escenarios"):
        for e in ficha.get(tipo) or []:
            destino = carpeta / f"{tipo}_{re.sub(r'[^A-Za-z0-9_-]', '_', str(e['id']))}"
            destino.mkdir(parents=True, exist_ok=True)
            lista = []
            for n, (t, plano) in enumerate(instantes(e, tipo, ficha["planos"], duracion), 1):
                ruta = destino / f"{n}_{t:07.2f}s.jpg"
                extraer_frame(video, t, ruta)
                lista.append((ruta, t, plano))
            resultado[(tipo, e["id"])] = lista
    return resultado


# --------------------------------------------------------------------------- prompt y modelo

def describir(e: dict, tipo: str) -> str:
    if tipo == "personajes":
        dv = e.get("descripcion_visual") or {}
        ropa = "; ".join(f"look_id {l.get('id')}: {l.get('prenda_superior', '')}, "
                         f"{l.get('prenda_inferior', '')}" for l in e.get("looks") or [])
        return (f"{dv.get('cabeza', '')}. {dv.get('piel_o_superficie', '')}. "
                f"{dv.get('rasgo_memorable', '')}. Ropa: {ropa}")
    return f"{e.get('arquitectura_y_decorado', '')}. {e.get('momento_del_dia', '')}"


def construir_prompt(tipo: str, grupo: list, frames: dict) -> tuple:
    rutas, lineas = [], []
    for e in grupo:
        propios = frames[(tipo, e["id"])]
        primero = len(rutas) + 1
        rutas += [str(r) for r, _, _ in propios]
        otros = any(len(p.get("personajes_en_plano") or []) > 1 for _, _, p in propios)
        nota = (" En estas imágenes pueden salir otros personajes: describe solo a este."
                if tipo == "personajes" and otros else "")
        lineas.append(f"- {e['id']} = {e.get('nombre', '')} (imágenes {primero} a {len(rutas)}). "
                      f"{describir(e, tipo)}{nota}")

    if tipo == "personajes":
        formato = ('{"P1": {"colores_hex": {"piel": "#RRGGBB", "cabello": "#RRGGBB", "ojos": "#RRGGBB"},\n'
                   '  "iluminacion_personaje": {"luz_clave": "dirección y tono", "luz_clave_kelvin": 4000},\n'
                   '  "medidas_aproximadas": {"ojos": "2cm ancho"},\n'
                   '  "looks_enriquecidos": [{"look_id": "L1", "colores_hex_ropa": {"prenda": "#RRGGBB"},\n'
                   '     "material_ropa": "texto", "textura_ropa": "texto"}]}}')
        tarea = "Describe el aspecto de cada personaje."
    else:
        formato = ('{"E1": {"paleta_hex": {"primario": "#RRGGBB", "secundario": "#RRGGBB"},\n'
                   '  "iluminacion_tecnica": {"temperatura_global": "texto", "temperatura_global_kelvin": 4500},\n'
                   '  "objetos_medidos": {"objeto": "120x60cm"},\n'
                   '  "materiales_superficies": {"paredes": "texto", "suelo": "texto"}}}')
        tarea = "Describe solo el ambiente de cada escenario, sin los personajes."

    prompt = (f"{tarea}\n\n" + "\n".join(lineas) +
              "\n\nResponde ÚNICAMENTE con un objeto JSON cuyas claves sean exactamente estos ids: "
              + ", ".join(str(e["id"]) for e in grupo) + ".\nFormato (los valores son de ejemplo):\n"
              + formato + "\nColores en #RRGGBB mayúsculas. Kelvin entero entre 2000 y 7000. "
              "Usa solo lo que se ve: si algo no es visible, omite el campo.")
    return prompt, rutas


def llamar_modelo(prompt: str, rutas: list) -> str:
    try:
        from llm.orchestrator import call
        from llm.types import LLMRequest
    except ImportError:
        from src.llm.orchestrator import call
        from src.llm.types import LLMRequest
    pedido = LLMRequest(
        system="Eres un experto en análisis visual técnico para generación de video.",
        prompt=prompt, step_name="enriquecimiento_visual", json_schema=None,
        temperature=0.2, max_output_tokens=4096, image_paths=rutas, image_detail="auto",
        model_override=os.getenv("ENRIQUECIMIENTO_MODELO") or None)
    respuesta = call("enriquecimiento_visual", pedido)
    proveedor = str(getattr(respuesta, "provider", "gemini")).lower()
    if "gemini" not in proveedor:
        # otro proveedor podría no ver las imágenes e inventar los datos
        raise RuntimeError(f"Respondió '{proveedor}' y no Gemini; se descarta")
    return respuesta.text


def leer_json(texto: str) -> dict:
    i, f = texto.find("{"), texto.rfind("}")
    if i < 0 or f < i:
        raise ValueError("la respuesta no contiene JSON")
    datos = json.loads(texto[i:f + 1])
    if not isinstance(datos, dict):
        raise ValueError("la respuesta no es un objeto JSON")
    return datos


# --------------------------------------------------------------------------- limpieza y unión

def limpiar(datos: dict, tipo: str) -> dict:
    """Descarta colores y temperaturas inválidos. Lanza ValueError si falta lo esencial."""
    def colores(d):
        if not isinstance(d, dict):
            return {}
        return {k: v.strip().upper() for k, v in d.items()
                if isinstance(v, str) and HEX.match(v.strip().upper())}

    def luz(d):
        if not isinstance(d, dict):
            return {}
        d = dict(d)
        for k, v in list(d.items()):
            m = re.search(r"(\d{4})\s*K\b", v) if isinstance(v, str) else None
            if m:
                d.setdefault(f"{k}_kelvin", int(m.group(1)))
        for k in [k for k in d if k.endswith("_kelvin")]:
            if not (isinstance(d[k], (int, float)) and 2000 <= d[k] <= 7000):
                del d[k]
        return d

    if not isinstance(datos, dict):
        raise ValueError("datos vacíos")
    datos = dict(datos)
    if tipo == "personajes":
        principal = "colores_hex"
        datos["iluminacion_personaje"] = luz(datos.get("iluminacion_personaje"))
        looks = datos.get("looks_enriquecidos")
        datos["looks_enriquecidos"] = [
            {**l, "colores_hex_ropa": colores(l.get("colores_hex_ropa"))}
            for l in (looks if isinstance(looks, list) else []) if isinstance(l, dict)]
    else:
        principal = "paleta_hex"
        datos["iluminacion_tecnica"] = luz(datos.get("iluminacion_tecnica"))
    datos[principal] = colores(datos.get(principal))
    if not datos[principal]:
        raise ValueError(f"sin '{principal}' válido")
    return datos


def unir(entidad: dict, datos: dict) -> tuple:
    nueva, agregados = deepcopy(entidad), 0
    for k, v in datos.items():
        if k not in PROTEGIDOS and k != "looks_enriquecidos" and v not in (None, "", {}, []):
            nueva[k] = v
            agregados += 1
    por_id = {l.get("look_id"): l for l in datos.get("looks_enriquecidos") or []}
    for look in nueva.get("looks") or []:
        for k, v in (por_id.get(look.get("id")) or {}).items():
            if k != "look_id" and k not in look and v not in (None, "", {}):
                look[k] = v
    return nueva, agregados


# --------------------------------------------------------------------------- flujo

def enriquecer(ficha: dict, video, progreso=None, llamar=None) -> tuple:
    video = Path(video)
    if not video.is_file():
        raise FileNotFoundError(f"No existe el video: {video}")
    llamar = llamar or llamar_modelo
    inicio_t = time.time()
    duracion = duracion_video(video)
    validar(ficha, duracion)
    final = deepcopy(ficha)
    st = {"personajes_enriquecidos": 0, "escenarios_enriquecidos": 0, "campos_agregados": 0,
          "tiempo_total_s": 0.0, "llamadas_llm": 0, "frames_analizados": 0, "errores": []}
    total = len(ficha.get("personajes") or []) + len(ficha.get("escenarios") or [])
    hechos = 0

    with tempfile.TemporaryDirectory() as tmp:
        frames = preparar_frames(ficha, video, Path(tmp), duracion)
        for tipo, tam in (("personajes", PERSONAJES_POR_LLAMADA),
                          ("escenarios", ESCENARIOS_POR_LLAMADA)):
            con_frames = []
            for e in ficha.get(tipo) or []:
                if frames[(tipo, e["id"])]:
                    con_frames.append(e)
                else:
                    st["errores"].append(f"{e['id']}: no aparece en ningún plano")
            for i in range(0, len(con_frames), tam):
                pendientes = con_frames[i:i + tam]
                motivos = {}
                for intento in (1, 2):
                    if not pendientes:
                        break
                    if intento == 2:
                        time.sleep(PAUSA_REINTENTO_S)
                    prompt, rutas = construir_prompt(tipo, pendientes, frames)
                    st["llamadas_llm"] += 1
                    try:
                        respuesta = leer_json(llamar(prompt, rutas))
                    except Exception as exc:  # 503, 429, JSON roto, etc.
                        motivos = {e["id"]: str(exc)[:200] for e in pendientes}
                        logger.warning("Intento %s falló: %s", intento, exc)
                        continue
                    st["frames_analizados"] += len(rutas)
                    faltan = []
                    for e in pendientes:
                        try:
                            datos = limpiar(respuesta.get(e["id"]), tipo)
                        except ValueError as exc:
                            motivos[e["id"]] = str(exc)
                            faltan.append(e)
                            continue
                        pos = next(n for n, x in enumerate(final[tipo]) if x["id"] == e["id"])
                        final[tipo][pos], agregados = unir(final[tipo][pos], datos)
                        st[f"{tipo}_enriquecidos"] += 1
                        st["campos_agregados"] += agregados
                        hechos += 1
                        if progreso:
                            progreso({"progreso": hechos / total, "detalle": f"Listo {e['id']}",
                                      "entidades_procesadas": hechos, "total_entidades": total})
                    pendientes = faltan
                st["errores"] += [f"{e['id']}: {motivos.get(e['id'], 'sin datos')}"
                                  for e in pendientes]

    st["tiempo_total_s"] = time.time() - inicio_t
    return final, st


def enriquecer_ficha_con_frames(ficha_maestra: dict, video_id: str, frames_dir=None,
                                progress_callback=None, chat_fn=None) -> tuple:
    """Reemplazo directo de la función anterior."""
    if frames_dir is None:
        try:
            from constants import get_preprocessed_dir
        except ImportError:
            from src.constants import get_preprocessed_dir
        frames_dir = get_preprocessed_dir()
    carpeta = Path(frames_dir) / video_id
    candidatos = [carpeta / f"{video_id}_cfr.mp4", *sorted(carpeta.glob("*.mp4"))]
    video = next((v for v in candidatos if v.is_file()), None)
    if video is None:
        raise FileNotFoundError(f"No hay video .mp4 en {carpeta}")
    return enriquecer(ficha_maestra, video, progress_callback, chat_fn)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--ficha", required=True)
    ap.add_argument("--salida")
    ap.add_argument("--solo-frames", help="guarda los frames elegidos, sin llamar a la API")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO)
    ficha = cargar_ficha(args.ficha)

    if args.solo_frames:
        duracion = duracion_video(Path(args.video))
        validar(ficha, duracion)
        frames = preparar_frames(ficha, Path(args.video), Path(args.solo_frames), duracion)
        for (tipo, eid), lista in frames.items():
            print(f"{tipo} {eid}: {[t for _, t, _ in lista] or 'SIN PLANOS'}")
        print(f"Revisa las imágenes en {Path(args.solo_frames).resolve()} (no se llamó a la API)")
        return

    if not args.salida:
        ap.error("falta --salida o --solo-frames")
    if Path(args.salida).resolve() == Path(args.ficha).resolve():
        ap.error("--salida no puede ser el mismo archivo que --ficha")
    raiz = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(raiz / "src"), str(raiz)]
    try:
        from dotenv import load_dotenv
        load_dotenv(raiz / ".env")
    except ImportError:
        pass
    final, st = enriquecer(ficha, args.video)
    Path(args.salida).write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(st, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
