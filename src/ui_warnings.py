"""
ui_warnings.py -- Sistema de warnings visibles en UI de Streamlit.

FASE 4: Muestra divergencias detectadas en banners/alertas para el usuario.
"""
from __future__ import annotations

from typing import Any


def mostrar_divergencias_en_ui(divergencias: list[dict[str, Any]]) -> None:
    """Muestra divergencias en la UI de Streamlit con banners coloridos.
    
    Args:
        divergencias: lista retornada por validar_cambios_aplicados()
    
    Efecto:
        Renderiza st.warning() o st.error() según severidad
    """
    import streamlit as st
    
    if not divergencias:
        st.success("✅ Desglose generado sin divergencias detectadas")
        return
    
    # Agrupar por severidad
    errores = [d for d in divergencias if d.get("severidad") == "error"]
    warnings = [d for d in divergencias if d.get("severidad") == "warning"]
    
    if errores:
        st.error(f"❌ **{len(errores)} error(es) crítico(s) detectado(s)**")
        
        with st.expander("Ver detalles de errores", expanded=True):
            for i, div in enumerate(errores, 1):
                tipo = div.get("tipo", "desconocido")
                desc = div.get("descripcion", "Sin descripción")
                datos = div.get("datos", {})
                
                st.markdown(f"**{i}. {tipo}**")
                st.markdown(f"> {desc}")
                
                # Mostrar datos específicos según tipo
                if tipo == "especie_divergente" and datos:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Escena", datos.get("escena_id", "?"))
                    with col2:
                        st.metric("Esperado", datos.get("esperado", ""))
                    with col3:
                        st.metric("Encontrado", datos.get("encontrado", ""))
                
                st.markdown("---")
    
    if warnings:
        st.warning(f"⚠️ **{len(warnings)} advertencia(s) detectada(s)**")
        
        with st.expander("Ver detalles de advertencias", expanded=False):
            for i, div in enumerate(warnings, 1):
                tipo = div.get("tipo", "desconocido")
                desc = div.get("descripcion", "Sin descripción")
                datos = div.get("datos", {})
                
                st.markdown(f"**{i}. {tipo}**")
                st.markdown(f"> {desc}")
                
                # Mostrar datos específicos según tipo
                if tipo == "dialogos_exceden_tiempo" and datos:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Escena", datos.get("escena_id", "?"))
                    with col2:
                        st.metric("Palabras", datos.get("palabras", 0))
                    with col3:
                        st.metric("Exceso", f"+{datos.get('exceso_s', 0)}s")
                
                elif tipo == "cambio_no_propagado" and datos:
                    st.info(f"🔍 Término buscado: **{datos.get('termino', '')}**")
                
                st.markdown("---")
    
    # Sugerencias de acción
    if errores:
        st.info(
            "💡 **Sugerencia:** Los errores críticos requieren corrección. "
            "Puedes regenerar el desglose o ajustar la versión elegida en Paso 2."
        )
    elif warnings:
        st.info(
            "💡 **Sugerencia:** Las advertencias son informativas. "
            "Puedes continuar o regenerar si lo prefieres."
        )


def mostrar_resumen_metricas(session_id: str) -> None:
    """Muestra resumen de métricas de la sesión actual en sidebar.
    
    Args:
        session_id: ID de la sesión actual
    
    Efecto:
        Renderiza métricas en st.sidebar
    """
    import streamlit as st
    from telemetry import obtener_metricas
    from datetime import datetime
    
    fecha_hoy = datetime.now().strftime("%Y-%m-%d")
    metricas = obtener_metricas(fecha_hoy)
    
    if not metricas:
        return
    
    # Filtrar métricas de esta sesión
    metricas_sesion = [
        m for m in metricas
        if m.get("datos", {}).get("session_id") == session_id
        or m.get("datos", {}).get("proyecto_id") == session_id
    ]
    
    if not metricas_sesion:
        return
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Métricas de esta sesión")
    
    # Contar eventos por paso
    eventos_por_paso = {}
    for m in metricas_sesion:
        paso = m.get("paso", "desconocido")
        eventos_por_paso[paso] = eventos_por_paso.get(paso, 0) + 1
    
    # Contar divergencias totales
    divergencias_totales = sum(
        m.get("datos", {}).get("num_divergencias", 0)
        for m in metricas_sesion
        if "num_divergencias" in m.get("datos", {})
    )
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        st.metric("Eventos", len(metricas_sesion))
    with col2:
        st.metric("Divergencias", divergencias_totales)
    
    # Mostrar últimos 3 eventos
    if metricas_sesion:
        st.sidebar.markdown("**Últimos eventos:**")
        for m in metricas_sesion[-3:]:
            timestamp = m.get("timestamp", "")
            paso = m.get("paso", "")
            accion = m.get("accion", "")
            # Mostrar solo hora:minuto
            hora = timestamp.split("T")[1][:5] if "T" in timestamp else ""
            st.sidebar.caption(f"🕐 {hora} - {paso}: {accion}")


def generar_dashboard_html(output_path: str = "data/metrics/dashboard.html") -> str:
    """Genera dashboard HTML con gráficos de métricas históricas.
    
    Args:
        output_path: ruta donde guardar el dashboard
    
    Returns:
        Ruta del archivo generado
    """
    from telemetry import obtener_metricas
    from datetime import datetime, timedelta
    from pathlib import Path
    import json
    
    # Obtener métricas de los últimos 7 días
    metricas_por_dia = {}
    for i in range(7):
        fecha = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        metricas = obtener_metricas(fecha)
        if metricas:
            metricas_por_dia[fecha] = metricas
    
    if not metricas_por_dia:
        # No hay datos, generar dashboard vacío
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Dashboard de Métricas - ProyectoTikTok</title>
            <meta charset="utf-8">
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }
                h1 { color: #333; }
                .empty { text-align: center; padding: 60px; color: #666; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Dashboard de Métricas</h1>
                <div class="empty">
                    <p>No hay métricas disponibles aún.</p>
                    <p>Las métricas se registrarán automáticamente al usar la aplicación.</p>
                </div>
            </div>
        </body>
        </html>
        """
    else:
        # Analizar datos
        divergencias_por_dia = {}
        pasos_mas_usados = {}
        
        for fecha, metricas in metricas_por_dia.items():
            # Contar divergencias
            div_count = sum(
                m.get("datos", {}).get("num_divergencias", 0)
                for m in metricas
                if "num_divergencias" in m.get("datos", {})
            )
            divergencias_por_dia[fecha] = div_count
            
            # Contar pasos
            for m in metricas:
                paso = m.get("paso", "desconocido")
                pasos_mas_usados[paso] = pasos_mas_usados.get(paso, 0) + 1
        
        # Generar HTML
        fechas = sorted(divergencias_por_dia.keys())
        valores = [divergencias_por_dia[f] for f in fechas]
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Dashboard de Métricas - ProyectoTikTok</title>
            <meta charset="utf-8">
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }}
                h1 {{ color: #333; }}
                .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
                .metric-card {{ background: #f9f9f9; padding: 20px; border-radius: 8px; text-align: center; }}
                .metric-value {{ font-size: 36px; font-weight: bold; color: #2196F3; }}
                .metric-label {{ color: #666; margin-top: 8px; }}
                .chart-container {{ margin: 30px 0; }}
                canvas {{ max-height: 400px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Dashboard de Métricas - ProyectoTikTok</h1>
                
                <div class="metrics-grid">
                    <div class="metric-card">
                        <div class="metric-value">{sum(valores)}</div>
                        <div class="metric-label">Divergencias totales (7 días)</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{len(metricas_por_dia)}</div>
                        <div class="metric-label">Días con actividad</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{sum(len(m) for m in metricas_por_dia.values())}</div>
                        <div class="metric-label">Eventos registrados</div>
                    </div>
                </div>
                
                <div class="chart-container">
                    <h2>Divergencias por día (últimos 7 días)</h2>
                    <canvas id="divergenciasChart"></canvas>
                </div>
                
                <div class="chart-container">
                    <h2>Pasos más usados</h2>
                    <canvas id="pasosChart"></canvas>
                </div>
            </div>
            
            <script>
                // Gráfico de divergencias por día
                new Chart(document.getElementById('divergenciasChart'), {{
                    type: 'line',
                    data: {{
                        labels: {json.dumps(fechas)},
                        datasets: [{{
                            label: 'Divergencias detectadas',
                            data: {json.dumps(valores)},
                            borderColor: '#2196F3',
                            backgroundColor: 'rgba(33, 150, 243, 0.1)',
                            tension: 0.3
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        scales: {{
                            y: {{ beginAtZero: true }}
                        }}
                    }}
                }});
                
                // Gráfico de pasos más usados
                const pasosLabels = {json.dumps(list(pasos_mas_usados.keys())[:5])};
                const pasosData = {json.dumps([pasos_mas_usados[k] for k in list(pasos_mas_usados.keys())[:5]])};
                
                new Chart(document.getElementById('pasosChart'), {{
                    type: 'bar',
                    data: {{
                        labels: pasosLabels,
                        datasets: [{{
                            label: 'Número de eventos',
                            data: pasosData,
                            backgroundColor: '#4CAF50'
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        scales: {{
                            y: {{ beginAtZero: true }}
                        }}
                    }}
                }});
            </script>
        </body>
        </html>
        """
    
    # Escribir archivo
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return output_path
