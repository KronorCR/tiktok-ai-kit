"""
tests/baseline_regression.py

Baseline de comparación: ejecuta casos representativos y guarda resultados
actuales para medir mejoras después de implementar las fases 1-5.

Uso:
    python -m tests.baseline_regression --ejecutar
    python -m tests.baseline_regression --comparar baseline_2024-01-20.json
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Agregar src al path para imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from constants import get_sessions_dir
from session_store import crear_proyecto_nuevo, guardar_sesion_proyecto

# Casos de prueba representativos
BASELINE_CASES = [
    {
        "id": "caso_1_remake_animales",
        "descripcion": "Remake con video real, estilo animales marinos",
        "modo": "remake",
        "video_path": "tests/fixtures/video_ejemplo_1.mp4",  # Crear fixture
        "estilo_id": "animales-marinos",
        "duracion_s": 60,
    },
    {
        "id": "caso_2_nueva_historia_pulpo",
        "descripcion": "Nueva historia desde idea, estilo animales marinos",
        "modo": "nueva_historia",
        "idea_inicial": (
            "Un pulpo abogado descubre que puede vender objetos perdidos en el fondo del mar "
            "porque legalmente 'no tienen dueño si nadie los reclama en 90 días'. "
            "Monta un negocio vendiendo relojes, llaves y gafas a otros animales marinos. "
            "Todo va bien hasta que un pez detective nota que los objetos desaparecen "
            "justo antes de cumplir los 90 días. El pulpo usa sus 8 tentáculos para mover "
            "los objetos entre zonas del océano y reiniciar el contador. "
            "El detective prueba su teoría dejando un collar marcado. El pulpo lo mueve "
            "exactamente en el día 89. Final: el detective lo confronta con pruebas, "
            "pero el pulpo revela que técnicamente no violó ninguna ley porque 'mover no es robar'. "
            "Se va libre pero su reputación queda destruida."
        ),
        "estilo_id": "animales-marinos",
        "duracion_s": 60,
    },
    {
        "id": "caso_3_segunda_parte_humanos",
        "descripcion": "Segunda parte de video existente, estilo humano 3D",
        "modo": "segunda_parte",
        "video_path": "tests/fixtures/video_ejemplo_1.mp4",
        "estilo_id": "humano-3d-pelicula",
        "duracion_s": 72,
    },
    {
        "id": "caso_4_remake_pixar_largo",
        "descripcion": "Remake con duración larga (90s), estilo Pixar",
        "modo": "remake",
        "video_path": "tests/fixtures/video_ejemplo_2.mp4",
        "estilo_id": "caricatura-pixar",
        "duracion_s": 90,
    },
    {
        "id": "caso_5_nueva_historia_corta",
        "descripcion": "Nueva historia corta (30s), estilo realista",
        "modo": "nueva_historia",
        "idea_inicial": (
            "Una chef descubre que su restaurante favorito cierra porque nadie sabe que existe. "
            "Crea videos virales mostrando sus platos secretos. El restaurante se llena tanto "
            "que el dueño original pierde el control de su propia cocina."
        ),
        "estilo_id": "pelicula-realista",
        "duracion_s": 30,
    },
]


# ===========================================================================
# Detectores de problemas
# ===========================================================================

def detectar_cambios_no_propagados(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta si cambios de version_elegida no se aplicaron en breakdown."""
    problemas = []
    
    version = proyecto.get("version_elegida")
    breakdown = proyecto.get("breakdown")
    
    if not version or not breakdown:
        return problemas
    
    que_cambia = str(version.get("que_cambia") or "").lower()
    
    # Si dice "ninguno" o está vacío, no hay cambios que validar
    if not que_cambia or "ninguno" in que_cambia:
        return problemas
    
    # Extraer menciones de valores "antes" (heurística simple)
    # Buscar patrones como "en vez de X" o "reemplaza X por Y"
    import re
    patron_antes = r"(?:en vez de|reemplaza|cambia)\s+([^,\.]+?)(?:\s+por|\s+ahora|,)"
    matches = re.findall(patron_antes, que_cambia, re.IGNORECASE)
    
    if not matches:
        return problemas
    
    valores_antes = [m.strip() for m in matches]
    
    # Buscar menciones en breakdown.scenes
    for scene in breakdown.get("scenes", []):
        texto_escena = (
            str(scene.get("action", "")) + " " +
            str(scene.get("escenario", "")) + " " +
            " ".join(str(d.get("text", "")) for d in scene.get("dialogues", []))
        ).lower()
        
        for valor_antes in valores_antes:
            if valor_antes.lower() in texto_escena:
                problemas.append({
                    "tipo": "cambio_no_propagado",
                    "escena_id": scene.get("id"),
                    "valor_antiguo": valor_antes,
                    "donde": "action/dialogues/escenario",
                    "severidad": "alta"
                })
    
    return problemas


def detectar_especie_divergente(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta si especie de personajes diverge entre pasos."""
    problemas = []
    
    version = proyecto.get("version_elegida")
    breakdown = proyecto.get("breakdown")
    personajes_ficha = proyecto.get("personajes_completos") or []
    
    if not version or not breakdown:
        return problemas
    
    # Comparar version → breakdown
    for p_ver in version.get("personajes", []):
        pid = p_ver.get("id")
        especie_ver = str(p_ver.get("especie") or "").lower()
        
        # Buscar en breakdown.characters
        p_bd = next(
            (c for c in breakdown.get("characters", []) if c.get("id") == pid),
            None
        )
        
        if p_bd:
            especie_bd = str(p_bd.get("especie") or "").lower()
            if especie_ver and especie_bd and especie_ver != especie_bd:
                problemas.append({
                    "tipo": "especie_divergente",
                    "personaje_id": pid,
                    "version_especie": especie_ver,
                    "breakdown_especie": especie_bd,
                    "severidad": "media"
                })
        
        # Buscar en personajes_completos
        p_ficha = next(
            (f for f in personajes_ficha if f.get("id") == pid),
            None
        )
        
        if p_ficha:
            ancla = str(p_ficha.get("ancla_consistencia") or "").lower()
            if especie_ver and especie_ver not in ancla:
                problemas.append({
                    "tipo": "especie_no_en_ancla",
                    "personaje_id": pid,
                    "especie": especie_ver,
                    "ancla_consistencia": ancla[:100],
                    "severidad": "baja"
                })
    
    return problemas


def detectar_dialogos_exceden_tiempo(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta diálogos que no caben en el tiempo asignado a la escena."""
    problemas = []
    
    breakdown = proyecto.get("breakdown")
    if not breakdown:
        return problemas
    
    # Velocidad promedio: 2.5 palabras por segundo
    PALABRAS_POR_SEGUNDO = 2.5
    MARGEN_ACCION_S = 3  # Tiempo base para acción visual
    
    for scene in breakdown.get("scenes", []):
        duration_sec = int(scene.get("duration_sec") or 6)
        dialogues = scene.get("dialogues") or []
        
        # Contar palabras totales en diálogos
        total_palabras = sum(
            len(str(d.get("text", "")).split())
            for d in dialogues
        )
        
        # Tiempo necesario para diálogos
        tiempo_dialogos = total_palabras / PALABRAS_POR_SEGUNDO
        
        # Tiempo total necesario (acción + diálogos + margen)
        tiempo_necesario = MARGEN_ACCION_S + tiempo_dialogos + 1
        
        if tiempo_necesario > duration_sec:
            problemas.append({
                "tipo": "dialogos_exceden_tiempo",
                "escena_id": scene.get("id"),
                "duration_sec": duration_sec,
                "tiempo_necesario": round(tiempo_necesario, 1),
                "total_palabras": total_palabras,
                "exceso_segundos": round(tiempo_necesario - duration_sec, 1),
                "severidad": "media" if tiempo_necesario - duration_sec < 2 else "alta"
            })
    
    return problemas


def detectar_duracion_sugerida_ignorada(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta si duracion_sugerida_s del Paso 2 fue ignorada en Paso 3."""
    problemas = []
    
    version = proyecto.get("version_elegida")
    breakdown = proyecto.get("breakdown")
    
    if not version or not breakdown:
        return problemas
    
    duracion_sugerida = version.get("duracion_sugerida_s")
    duracion_proyecto = int(proyecto.get("duracion_s") or 0)
    duracion_breakdown = breakdown.get("total_seconds") or 0
    
    # Si LLM sugirió una duración diferente al objetivo
    if duracion_sugerida and duracion_sugerida != duracion_proyecto:
        # Verificar si breakdown usó la sugerida o la original
        # (Si está más cerca de original que de sugerida, se ignoró)
        diff_sugerida = abs(duracion_breakdown - duracion_sugerida)
        diff_original = abs(duracion_breakdown - duracion_proyecto)
        
        if diff_original < diff_sugerida:
            problemas.append({
                "tipo": "duracion_sugerida_ignorada",
                "duracion_objetivo": duracion_proyecto,
                "duracion_sugerida_llm": duracion_sugerida,
                "duracion_breakdown": duracion_breakdown,
                "motivo_sugerencia": version.get("duracion_motivo") or "N/A",
                "severidad": "media"
            })
    
    return problemas


def detectar_respuestas_truncadas(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta si alguna respuesta LLM fue truncada."""
    problemas = []
    
    # Verificar breakdown
    breakdown = proyecto.get("breakdown")
    if breakdown:
        scenes = breakdown.get("scenes") or []
        
        # Si tiene menos de 4 escenas, puede estar truncado
        if len(scenes) < 4:
            problemas.append({
                "tipo": "respuesta_truncada",
                "paso": "desglose",
                "num_escenas": len(scenes),
                "esperado_minimo": 4,
                "severidad": "alta"
            })
        
        # Si la última escena no tiene dialogues, puede estar truncada
        if scenes and not scenes[-1].get("dialogues"):
            problemas.append({
                "tipo": "respuesta_truncada",
                "paso": "desglose",
                "problema": "Última escena sin diálogos",
                "escena_id": scenes[-1].get("id"),
                "severidad": "media"
            })
    
    # Verificar personajes
    personajes = proyecto.get("personajes_completos") or []
    if personajes:
        for p in personajes:
            # Si falta prompt_visual_final, está truncado
            if not p.get("prompt_visual_final"):
                problemas.append({
                    "tipo": "respuesta_truncada",
                    "paso": "personajes",
                    "personaje_id": p.get("id"),
                    "problema": "Falta prompt_visual_final",
                    "severidad": "alta"
                })
    
    return problemas


# ===========================================================================
# Ejecución de baseline
# ===========================================================================

def crear_proyecto_desde_caso(caso: dict[str, Any]) -> dict[str, Any]:
    """Crea y ejecuta un proyecto completo desde un caso de prueba.
    
    NOTA: Esta es una versión MOCK para pruebas. En producción, ejecutaría
    el flujo real completo (Paso 1 → Paso 8).
    """
    print(f"  Creando proyecto desde caso: {caso['id']}")
    
    proyecto = crear_proyecto_nuevo()
    proyecto["modo"] = caso["modo"]
    proyecto["duracion_s"] = caso["duracion_s"]
    proyecto["estilo_id"] = caso["estilo_id"]
    
    if caso["modo"] == "nueva_historia":
        proyecto["idea_inicial"] = caso.get("idea_inicial", "")
    
    # MOCK: Simular que ya se completaron pasos 1-8
    # En producción, aquí iría el flujo real
    
    # Simular ficha_maestra (Paso 1)
    proyecto["ficha_maestra"] = {
        "tesis_central": "Los vacíos legales son tentadores, pero la ética no perdona.",
        "hook_texto": "¿Y si pudieras vender lo que nadie reclama?",
        "personajes": [
            {
                "id": "P1",
                "nombre": "Octavio",
                "rol": "protagonista",
                "especie": "pulpo",
                "descripcion_visual": "Pulpo abogado con traje de algas"
            },
            {
                "id": "P2",
                "nombre": "Detective Mero",
                "rol": "antagonista",
                "especie": "mero",
                "descripcion_visual": "Pez detective con placa oxidada"
            }
        ],
        "planos": [],
        "duracion_s": caso["duracion_s"]
    }
    
    # Simular version_elegida (Paso 2)
    proyecto["version_elegida"] = {
        "titulo": "El pulpo del tesoro fantasma",
        "angulo": "Giro del mecanismo",
        "que_cambia": "Mecanismo: en vez de objetos perdidos comunes (relojes, llaves), ahora vende MONEDAS DE ORO y COFRES de naufragios",
        "tesis_central": "Los vacíos legales son tentadores, pero la ética no perdona.",
        "sinopsis": "Octavio localiza naufragios centenarios y vende monedas de oro...",
        "hook_apertura": "¿Cuánto vale un tesoro que legalmente no tiene dueño?",
        "gancho_final": "El oro quedó en sus tentáculos, pero su honor se hundió.",
        "tono": "thriller_psicologico",
        "personajes": [
            {
                "id": "P1",
                "nombre": "Octavio",
                "rol": "protagonista",
                "especie": "pulpo",
                "rasgo_visual": "Mapa de tesoros enrollado",
                "descripcion_completa": "Pulpo historiador de 30 años obsesionado con naufragios"
            },
            {
                "id": "P2",
                "nombre": "Detective Mero",
                "rol": "antagonista",
                "especie": "mero",
                "rasgo_visual": "Brújula de latón y libreta",
                "descripcion_completa": "Mero archivista de 45 años con registros de naufragios"
            }
        ],
        "duracion_sugerida_s": 65,  # LLM sugirió 65s en vez de 60s
        "duracion_motivo": "Thriller necesita 5s extra para tensión"
    }
    
    # Simular breakdown (Paso 3) con PROBLEMAS INTENCIONALES para detectar
    proyecto["breakdown"] = {
        "characters": [
            {
                "id": "P1",
                "nombre": "Octavio",
                "especie": "pulpo",  # ← Correcto
                "rol": "protagonista",
                "edad_aparente": "30 años"
            },
            {
                "id": "P2",
                "nombre": "Detective Mero",
                "especie": "pez",  # ← PROBLEMA: cambió de "mero" a "pez" genérico
                "rol": "antagonista",
                "edad_aparente": "45 años"
            }
        ],
        "scenes": [
            {
                "id": 1,
                "titulo": "Descubrimiento del naufragio",
                "duration_sec": 6,
                "characters_present": ["P1"],
                "action": "Octavio nada hacia un naufragio y encuentra un reloj oxidado.",  # ← PROBLEMA: menciona "reloj" (valor antiguo)
                "escenario": "Naufragio centenario",
                "dialogues": [
                    {
                        "character_id": "P1",
                        "text": "¿Cuánto vale un tesoro que legalmente no tiene dueño?"
                    }
                ]
            },
            {
                "id": 2,
                "titulo": "La regla de los 90 días",
                "duration_sec": 7,
                "characters_present": ["P1"],
                "action": "Octavio anota en su libreta: Día 1 de 90. Sostiene una moneda de oro.",  # ← CORRECTO: menciona "moneda de oro"
                "escenario": "Cueva submarina",
                "dialogues": [
                    {
                        "character_id": "P1",
                        "text": "Si nadie reclama este tesoro en noventa días, será legalmente mío y podré venderlo a coleccionistas sin violar ninguna ley marítima internacional."  # ← PROBLEMA: 23 palabras = ~9s, no cabe en 7s
                    }
                ]
            },
            {
                "id": 3,
                "titulo": "Primera venta",
                "duration_sec": 6,
                "characters_present": ["P1"],
                "action": "Octavio vende llaves antiguas a un tiburón coleccionista.",  # ← PROBLEMA: menciona "llaves" (valor antiguo)
                "escenario": "Mercado submarino",
                "dialogues": []  # ← PROBLEMA: escena sin diálogos (posible truncamiento)
            }
        ],
        "total_seconds": 60,  # ← PROBLEMA: usó 60s (objetivo) en vez de 65s (sugerida)
        "hooks": [
            {"id": "H1", "texto_preview": "¿Cuánto vale un tesoro..."}
        ],
        "selected_hook_id": "H1",
        "has_cta": True
    }
    
    # Simular personajes_completos (Paso 4)
    proyecto["personajes_completos"] = [
        {
            "id": "P1",
            "nombre": "Octavio",
            "especie": "pulpo",
            "ancla_consistencia": "Pulpo morado con tentáculos ágiles, mapa enrollado...",  # ← Menciona "pulpo"
            "prompt_visual_final": "Cinematic portrait of Octavio, purple octopus..."
        },
        {
            "id": "P2",
            "nombre": "Detective Mero",
            "especie": "mero",
            "ancla_consistencia": "Pez grande marrón verdoso con cicatrices...",  # ← PROBLEMA: dice "pez" no "mero"
            "prompt_visual_final": ""  # ← PROBLEMA: vacío (posible truncamiento)
        }
    ]
    
    return proyecto


def ejecutar_baseline(output_dir: Path = None) -> dict[str, Any]:
    """Ejecuta todos los casos de baseline y guarda resultados."""
    if output_dir is None:
        output_dir = Path("tests/baseline_results")
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    resultados_completos = {
        "fecha_ejecucion": datetime.now().isoformat(),
        "timestamp": timestamp,
        "num_casos": len(BASELINE_CASES),
        "casos": []
    }
    
    print(f"\n{'='*60}")
    print(f"EJECUTANDO BASELINE - {len(BASELINE_CASES)} casos")
    print(f"{'='*60}\n")
    
    for idx, caso in enumerate(BASELINE_CASES, 1):
        print(f"[{idx}/{len(BASELINE_CASES)}] {caso['id']}")
        print(f"  Descripción: {caso['descripcion']}")
        
        try:
            # Crear y ejecutar proyecto
            proyecto = crear_proyecto_desde_caso(caso)
            
            # Detectar problemas
            print("  Detectando problemas...")
            problemas = {
                "cambios_no_propagados": detectar_cambios_no_propagados(proyecto),
                "especie_diverge": detectar_especie_divergente(proyecto),
                "dialogos_exceden_tiempo": detectar_dialogos_exceden_tiempo(proyecto),
                "duracion_sugerida_ignorada": detectar_duracion_sugerida_ignorada(proyecto),
                "respuestas_truncadas": detectar_respuestas_truncadas(proyecto)
            }
            
            # Contar problemas por severidad
            total_problemas = sum(len(v) for v in problemas.values())
            problemas_altos = sum(
                1 for p_list in problemas.values()
                for p in p_list if p.get("severidad") == "alta"
            )
            
            print(f"  Problemas encontrados: {total_problemas} (alta severidad: {problemas_altos})")
            
            # Guardar resultado del caso
            resultado_caso = {
                "caso_id": caso["id"],
                "descripcion": caso["descripcion"],
                "config": {k: v for k, v in caso.items() if k not in ("id", "descripcion")},
                "problemas": problemas,
                "metricas": {
                    "total_problemas": total_problemas,
                    "problemas_alta_severidad": problemas_altos,
                    "num_escenas": len(proyecto.get("breakdown", {}).get("scenes", [])),
                    "duracion_total": proyecto.get("breakdown", {}).get("total_seconds", 0)
                }
            }
            
            resultados_completos["casos"].append(resultado_caso)
            print(f"  ✓ Completado\n")
            
        except Exception as e:
            print(f"  ✗ Error: {e}\n")
            resultados_completos["casos"].append({
                "caso_id": caso["id"],
                "descripcion": caso["descripcion"],
                "error": str(e)
            })
    
    # Guardar resultados completos
    output_file = output_dir / f"baseline_{timestamp}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(resultados_completos, f, indent=2, ensure_ascii=False)
    
    # Generar reporte resumen
    generar_reporte_resumen(resultados_completos, output_dir / f"reporte_{timestamp}.txt")
    
    print(f"\n{'='*60}")
    print(f"BASELINE COMPLETADO")
    print(f"{'='*60}")
    print(f"Resultados guardados en: {output_file}")
    print(f"Reporte resumen: {output_dir / f'reporte_{timestamp}.txt'}")
    
    return resultados_completos


def generar_reporte_resumen(resultados: dict[str, Any], output_path: Path):
    """Genera un reporte de texto legible con resumen de problemas."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("="*60 + "\n")
        f.write("REPORTE BASELINE - RESUMEN DE PROBLEMAS\n")
        f.write("="*60 + "\n\n")
        f.write(f"Fecha: {resultados['fecha_ejecucion']}\n")
        f.write(f"Casos ejecutados: {resultados['num_casos']}\n\n")
        
        # Resumen por tipo de problema
        f.write("-"*60 + "\n")
        f.write("RESUMEN POR TIPO DE PROBLEMA\n")
        f.write("-"*60 + "\n\n")
        
        tipos_problema = {
            "cambios_no_propagados": 0,
            "especie_diverge": 0,
            "dialogos_exceden_tiempo": 0,
            "duracion_sugerida_ignorada": 0,
            "respuestas_truncadas": 0
        }
        
        for caso in resultados["casos"]:
            if "problemas" in caso:
                for tipo, problemas in caso["problemas"].items():
                    tipos_problema[tipo] += len(problemas)
        
        for tipo, count in tipos_problema.items():
            f.write(f"  {tipo}: {count}\n")
        
        f.write(f"\n  TOTAL: {sum(tipos_problema.values())}\n\n")
        
        # Detalle por caso
        f.write("-"*60 + "\n")
        f.write("DETALLE POR CASO\n")
        f.write("-"*60 + "\n\n")
        
        for caso in resultados["casos"]:
            f.write(f"Caso: {caso['caso_id']}\n")
            f.write(f"  {caso['descripcion']}\n")
            
            if "error" in caso:
                f.write(f"  ERROR: {caso['error']}\n\n")
                continue
            
            metricas = caso.get("metricas", {})
            f.write(f"  Total problemas: {metricas.get('total_problemas', 0)}\n")
            f.write(f"  Alta severidad: {metricas.get('problemas_alta_severidad', 0)}\n")
            
            # Listar problemas de alta severidad
            if caso.get("problemas"):
                problemas_altos = [
                    p for p_list in caso["problemas"].values()
                    for p in p_list if p.get("severidad") == "alta"
                ]
                if problemas_altos:
                    f.write(f"\n  Problemas ALTA severidad:\n")
                    for p in problemas_altos[:3]:  # Máximo 3 por caso
                        f.write(f"    - {p.get('tipo')}: {p}\n")
            
            f.write("\n")


def comparar_con_baseline(baseline_actual: str, baseline_anterior: str):
    """Compara dos baselines y muestra mejoras/regresiones."""
    with open(baseline_anterior, "r", encoding="utf-8") as f:
        anterior = json.load(f)
    
    with open(baseline_actual, "r", encoding="utf-8") as f:
        actual = json.load(f)
    
    print(f"\n{'='*60}")
    print(f"COMPARACIÓN DE BASELINES")
    print(f"{'='*60}\n")
    print(f"Anterior: {anterior['fecha_ejecucion']}")
    print(f"Actual:   {actual['fecha_ejecucion']}\n")
    
    # Comparar por tipo de problema
    print("-"*60)
    print("CAMBIOS POR TIPO DE PROBLEMA")
    print("-"*60 + "\n")
    
    tipos = [
        "cambios_no_propagados",
        "especie_diverge",
        "dialogos_exceden_tiempo",
        "duracion_sugerida_ignorada",
        "respuestas_truncadas"
    ]
    
    for tipo in tipos:
        count_anterior = sum(
            len(caso.get("problemas", {}).get(tipo, []))
            for caso in anterior.get("casos", [])
        )
        count_actual = sum(
            len(caso.get("problemas", {}).get(tipo, []))
            for caso in actual.get("casos", [])
        )
        
        diff = count_actual - count_anterior
        simbolo = "✓" if diff < 0 else ("✗" if diff > 0 else "=")
        
        print(f"  {simbolo} {tipo}: {count_anterior} → {count_actual} ({diff:+d})")
    
    print()


# ===========================================================================
# CLI
# ===========================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Baseline de comparación para mejoras")
    parser.add_argument(
        "--ejecutar",
        action="store_true",
        help="Ejecutar baseline y guardar resultados"
    )
    parser.add_argument(
        "--comparar",
        type=str,
        help="Comparar con baseline anterior (path al JSON)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="tests/baseline_results",
        help="Directorio de salida (default: tests/baseline_results)"
    )
    
    args = parser.parse_args()
    
    if args.ejecutar:
        resultados = ejecutar_baseline(Path(args.output_dir))
        
        if args.comparar:
            # Buscar el último baseline guardado
            baseline_files = sorted(Path(args.output_dir).glob("baseline_*.json"))
            if len(baseline_files) >= 2:
                comparar_con_baseline(
                    str(baseline_files[-1]),  # Actual (recién generado)
                    args.comparar
                )
    
    elif args.comparar:
        # Solo comparar
        baseline_files = sorted(Path(args.output_dir).glob("baseline_*.json"))
        if len(baseline_files) < 1:
            print("Error: No hay baselines para comparar")
            sys.exit(1)
        
        comparar_con_baseline(
            str(baseline_files[-1]),
            args.comparar
        )
    
    else:
        parser.print_help()
