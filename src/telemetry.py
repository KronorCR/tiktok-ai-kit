"""
src/telemetry.py

Sistema de telemetría para registrar métricas del flujo de generación.

Registra eventos en formato JSONL para análisis posterior.
Permite medir mejoras después de cada fase de optimización.

Uso:
    from telemetry import registrar_metrica, registrar_lectura_incorrecta
    
    registrar_metrica("desglose", session_id, "duracion_s", 45.2)
    registrar_lectura_incorrecta("desglose", "tesis", "version_elegida", "ficha_maestra")
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from constants import get_sessions_dir

# Directorio de métricas (junto a sessions)
METRICS_DIR = Path("data/metrics")


def _get_metrics_dir() -> Path:
    """Obtiene el directorio de métricas, creándolo si no existe."""
    metrics_dir = METRICS_DIR
    metrics_dir.mkdir(parents=True, exist_ok=True)
    return metrics_dir


def _get_metrics_file(fecha: Optional[str] = None) -> Path:
    """Obtiene el archivo de métricas del día (formato JSONL)."""
    if fecha is None:
        fecha = datetime.now().strftime("%Y-%m-%d")
    
    metrics_dir = _get_metrics_dir()
    return metrics_dir / f"metrics_{fecha}.jsonl"


def registrar_metrica(
    paso: str,
    proyecto_id: str,
    metrica: str,
    valor: Any,
    contexto: Optional[dict[str, Any]] = None
) -> None:
    """Registra una métrica en el archivo JSONL del día.
    
    Args:
        paso: Identificador del paso (historia, desglose, personajes, etc.)
        proyecto_id: session_id del proyecto
        metrica: Nombre de la métrica (ej: "duracion_s", "num_escenas", "fuente_tesis")
        valor: Valor de la métrica (puede ser int, float, str, dict, list)
        contexto: Información adicional opcional
    
    Ejemplo:
        registrar_metrica("desglose", "abc123", "duracion_s", 65.3)
        registrar_metrica("desglose", "abc123", "fuente_tesis", "version_elegida")
    """
    timestamp = datetime.now().isoformat()
    
    registro = {
        "timestamp": timestamp,
        "paso": paso,
        "proyecto_id": proyecto_id,
        "metrica": metrica,
        "valor": valor
    }
    
    if contexto:
        registro["contexto"] = contexto
    
    # Append a archivo JSONL
    metrics_file = _get_metrics_file()
    try:
        with open(metrics_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    except Exception as e:
        # No fallar el flujo si no se puede escribir métrica
        print(f"[telemetry] Error al escribir métrica: {e}")


def registrar_lectura_incorrecta(
    paso: str,
    campo: str,
    fuente_correcta: str,
    fuente_usada: str,
    proyecto_id: Optional[str] = None
) -> None:
    """Registra cuando un paso lee de un lugar incorrecto.
    
    Args:
        paso: Paso donde ocurrió la lectura incorrecta
        campo: Campo que se leyó (ej: "tesis", "personajes", "duracion_s")
        fuente_correcta: De dónde debió leer (ej: "version_elegida")
        fuente_usada: De dónde leyó realmente (ej: "ficha_maestra")
        proyecto_id: session_id del proyecto (opcional)
    
    Ejemplo:
        registrar_lectura_incorrecta(
            "desglose",
            "tesis",
            "version_elegida",
            "ficha_maestra"
        )
    """
    registrar_metrica(
        paso=paso,
        proyecto_id=proyecto_id or "unknown",
        metrica="lectura_incorrecta",
        valor={
            "campo": campo,
            "fuente_correcta": fuente_correcta,
            "fuente_usada": fuente_usada
        }
    )


def registrar_evento(
    evento: Optional[str] = None,
    proyecto_id: Optional[str] = None,
    detalles: Optional[dict[str, Any]] = None,
    **kwargs: Any
) -> None:
    """Registra un evento general del flujo.
    
    Args:
        evento: Tipo de evento (ej: "version_elegida", "desglose_generado") [opcional]
        proyecto_id: session_id del proyecto [opcional]
        detalles: Información adicional del evento
        **kwargs: Parámetros adicionales (paso, accion, etc.)
    
    Ejemplo:
        registrar_evento("version_elegida", session_id, {
            "version_num": 2,
            "titulo": "El pulpo del tesoro",
            "que_cambia": "Mecanismo: relojes → monedas"
        })
        registrar_evento("desglose", session_id, {...}, paso="desglose", accion="generar")
        registrar_evento()  # Válido, no hace nada
    """
    # Si no hay evento ni proyecto_id, no registrar nada (llamada vacía)
    if not evento and not proyecto_id:
        return
    
    # Extraer paso si está en kwargs, sino usar "evento"
    paso = kwargs.pop("paso", "evento")
    
    # Merge detalles con kwargs restantes
    valor = detalles or {}
    if kwargs:
        if isinstance(valor, dict):
            valor.update(kwargs)
        else:
            valor = {"valor_original": valor, **kwargs}
    
    registrar_metrica(
        paso=paso,
        proyecto_id=proyecto_id or "unknown",
        metrica=evento or "evento_generico",
        valor=valor
    )


def registrar_error(
    paso: str,
    proyecto_id: str,
    error: str,
    tipo_error: str = "generic",
    contexto: Optional[dict[str, Any]] = None
) -> None:
    """Registra un error durante el flujo.
    
    Args:
        paso: Paso donde ocurrió el error
        proyecto_id: session_id del proyecto
        error: Mensaje de error
        tipo_error: Tipo de error (validation, llm, timeout, etc.)
        contexto: Contexto adicional del error
    
    Ejemplo:
        registrar_error(
            "desglose",
            session_id,
            "LLM no devolvió escenas válidas",
            tipo_error="validation",
            contexto={"provider": "groq", "intento": 3}
        )
    """
    registrar_metrica(
        paso=paso,
        proyecto_id=proyecto_id,
        metrica="error",
        valor={
            "tipo": tipo_error,
            "mensaje": error,
            "contexto": contexto or {}
        }
    )


def analizar_metricas(fecha: Optional[str] = None) -> dict[str, Any]:
    """Analiza las métricas de un día y genera estadísticas.
    
    Args:
        fecha: Fecha en formato YYYY-MM-DD (default: hoy)
    
    Returns:
        dict con estadísticas agregadas
    
    Ejemplo:
        stats = analizar_metricas("2024-01-20")
        print(f"Lecturas incorrectas: {stats['lecturas_incorrectas']['total']}")
    """
    metrics_file = _get_metrics_file(fecha)
    
    if not metrics_file.exists():
        return {
            "fecha": fecha or datetime.now().strftime("%Y-%m-%d"),
            "total_registros": 0,
            "mensaje": "No hay métricas para esta fecha"
        }
    
    # Leer todas las métricas
    metricas = []
    with open(metrics_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                metricas.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    
    # Agrupar por tipo
    por_paso = {}
    lecturas_incorrectas = []
    errores = []
    
    for m in metricas:
        paso = m.get("paso", "unknown")
        metrica = m.get("metrica", "")
        valor = m.get("valor")
        
        # Contar por paso
        if paso not in por_paso:
            por_paso[paso] = {"total": 0, "metricas": {}}
        por_paso[paso]["total"] += 1
        
        # Agrupar métricas específicas
        if metrica not in por_paso[paso]["metricas"]:
            por_paso[paso]["metricas"][metrica] = []
        por_paso[paso]["metricas"][metrica].append(valor)
        
        # Detectar lecturas incorrectas
        if metrica == "lectura_incorrecta":
            lecturas_incorrectas.append({
                "paso": paso,
                "campo": valor.get("campo"),
                "fuente_correcta": valor.get("fuente_correcta"),
                "fuente_usada": valor.get("fuente_usada"),
                "timestamp": m.get("timestamp")
            })
        
        # Detectar errores
        if metrica == "error":
            errores.append({
                "paso": paso,
                "tipo": valor.get("tipo"),
                "mensaje": valor.get("mensaje"),
                "timestamp": m.get("timestamp")
            })
    
    return {
        "fecha": fecha or datetime.now().strftime("%Y-%m-%d"),
        "total_registros": len(metricas),
        "por_paso": por_paso,
        "lecturas_incorrectas": {
            "total": len(lecturas_incorrectas),
            "detalles": lecturas_incorrectas
        },
        "errores": {
            "total": len(errores),
            "detalles": errores
        }
    }


def generar_reporte_metricas(fecha: Optional[str] = None, output_path: Optional[Path] = None) -> str:
    """Genera un reporte legible de las métricas del día.
    
    Args:
        fecha: Fecha en formato YYYY-MM-DD (default: hoy)
        output_path: Path donde guardar el reporte (default: metrics_DIR/reporte_YYYY-MM-DD.txt)
    
    Returns:
        Texto del reporte
    """
    stats = analizar_metricas(fecha)
    
    if output_path is None:
        output_path = _get_metrics_dir() / f"reporte_{stats['fecha']}.txt"
    
    # Generar texto del reporte
    lineas = []
    lineas.append("=" * 60)
    lineas.append(f"REPORTE DE MÉTRICAS - {stats['fecha']}")
    lineas.append("=" * 60)
    lineas.append("")
    lineas.append(f"Total registros: {stats['total_registros']}")
    lineas.append("")
    
    # Resumen por paso
    lineas.append("-" * 60)
    lineas.append("REGISTROS POR PASO")
    lineas.append("-" * 60)
    for paso, data in sorted(stats["por_paso"].items()):
        lineas.append(f"  {paso}: {data['total']} registros")
    lineas.append("")
    
    # Lecturas incorrectas
    if stats["lecturas_incorrectas"]["total"] > 0:
        lineas.append("-" * 60)
        lineas.append("⚠️ LECTURAS INCORRECTAS")
        lineas.append("-" * 60)
        lineas.append(f"Total: {stats['lecturas_incorrectas']['total']}")
        lineas.append("")
        for li in stats["lecturas_incorrectas"]["detalles"][:10]:  # Primeras 10
            lineas.append(f"  [{li['timestamp']}] {li['paso']}")
            lineas.append(f"    Campo: {li['campo']}")
            lineas.append(f"    Debió leer de: {li['fuente_correcta']}")
            lineas.append(f"    Leyó de: {li['fuente_usada']}")
            lineas.append("")
    else:
        lineas.append("-" * 60)
        lineas.append("✓ LECTURAS CORRECTAS")
        lineas.append("-" * 60)
        lineas.append("No se detectaron lecturas incorrectas.")
        lineas.append("")
    
    # Errores
    if stats["errores"]["total"] > 0:
        lineas.append("-" * 60)
        lineas.append("❌ ERRORES")
        lineas.append("-" * 60)
        lineas.append(f"Total: {stats['errores']['total']}")
        lineas.append("")
        for err in stats["errores"]["detalles"][:10]:  # Primeros 10
            lineas.append(f"  [{err['timestamp']}] {err['paso']}")
            lineas.append(f"    Tipo: {err['tipo']}")
            lineas.append(f"    Mensaje: {err['mensaje']}")
            lineas.append("")
    
    reporte_txt = "\n".join(lineas)
    
    # Guardar reporte
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(reporte_txt)
    
    return reporte_txt


# ===========================================================================
# CLI para análisis de métricas
# ===========================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Analizar métricas del día")
    parser.add_argument(
        "--fecha",
        type=str,
        help="Fecha en formato YYYY-MM-DD (default: hoy)"
    )
    parser.add_argument(
        "--reporte",
        action="store_true",
        help="Generar reporte legible"
    )
    
    args = parser.parse_args()
    
    if args.reporte:
        reporte = generar_reporte_metricas(args.fecha)
        print(reporte)
    else:
        stats = analizar_metricas(args.fecha)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
