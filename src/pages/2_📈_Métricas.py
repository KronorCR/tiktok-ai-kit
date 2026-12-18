"""
Dashboard de métricas del orquestador LLM.
5 pestañas: Overview, Providers, Pasos, A/B Tests, Sugerencias.

Integrado como página múltiple de Streamlit en Railway.
Usa el tema visual de app_v2.py para coherencia.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from llm.metrics import obtener_metricas_periodo
from llm.suggestion_engine import SuggestionEngine
from llm.ab_testing import crear_test_ab, ejecutar_test_ab, listar_tests_ab, obtener_test_ab
from llm.config import CHAINS
from llm.types import LLMRequest
from db_cloud import get_conn as get_db_connection

# Importar tema de app_v2
from ui.theme import inyectar_tema, md_html, ACENTO, TEXTO, TEXTO_SUAVE, FONDO_TARJETA

st.set_page_config(
    page_title="Métricas Orquestador",
    page_icon="📊",
    layout="wide"
)

# Aplicar tema unificado
inyectar_tema()

# Hero compacto
st.markdown(
    md_html(f"""
    <div class="k-banner" style="margin-bottom:20px;">
        <div class="k-banner__icono">
            <svg class="k-banner__svg" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M3 3v8h8V3H3zm10 0v8h8V3h-8zM3 13v8h8v-8H3zm10 0v8h8v-8h-8z" fill="{ACENTO}" fill-opacity="0.9"/>
            </svg>
        </div>
        <div style="flex:1;">
            <div class="k-banner__paso">Monitoreo · Tiempo Real</div>
            <div class="k-banner__titulo">📊 Métricas del Orquestador LLM</div>
            <div class="k-banner__fila"><b>Aquí ves:</b> desempeño de providers, latencias, tasas de error y patrones de uso</div>
            <div class="k-banner__fila"><b>Obtienes:</b> insights para optimizar costos y calidad del orquestador</div>
        </div>
    </div>
    """),
    unsafe_allow_html=True
)

# Selector de período en card
col1, col2 = st.columns([3, 1])
with col2:
    periodo = st.selectbox(
        "Período",
        options=[7, 30, 90],
        format_func=lambda x: f"Últimos {x} días",
        index=1  # Default 30 días
    )

# Cargar métricas
with st.spinner("Cargando métricas..."):
    try:
        # Calcular rango de fechas
        end_date = datetime.now()
        start_date = end_date - timedelta(days=periodo)
        
        metrics = obtener_metricas_periodo(
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat()
        )
    except Exception as e:
        st.error(f"Error cargando métricas: {e}")
        st.info("Asegúrate de haber ejecutado el schema SQL en Turso o SQLite local.")
        st.stop()

# ====================================
# PESTAÑAS
# ====================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview",
    "🔌 Providers",
    "🔄 Pasos",
    "🧪 A/B Tests",
    "💡 Sugerencias"
])

# ====================================
# PESTAÑA 1: OVERVIEW
# ====================================
with tab1:
    st.markdown("### Resumen General")
    
    # Métricas principales en cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_requests = metrics.get('total_requests', 0)
        st.metric("Total Requests", f"{total_requests:,}")
    
    with col2:
        avg_latency = metrics.get('avg_latency_ms', 0)
        st.metric("Latencia Promedio", f"{avg_latency:.0f} ms")
    
    with col3:
        success_rate = metrics.get('success_rate', 0) * 100
        st.metric("Tasa de Éxito", f"{success_rate:.1f}%")
    
    with col4:
        total_tokens = metrics.get('total_tokens', 0)
        st.metric("Tokens Totales", f"{total_tokens:,}")
    
    st.markdown("---")
    
    # Gráfica de volumen en el tiempo
    st.markdown("#### 📈 Volumen de Requests")
    
    if 'timeline' in metrics and metrics['timeline']:
        df_time = pd.DataFrame(metrics['timeline'])
        fig = px.line(
            df_time,
            x='date',
            y='count',
            title="Requests por Día",
            labels={'date': 'Fecha', 'count': 'Requests'}
        )
        fig.update_traces(line_color=ACENTO, line_width=3)
        fig.update_layout(
            plot_bgcolor=FONDO_TARJETA,
            paper_bgcolor=FONDO_TARJETA,
            font_color=TEXTO,
            hovermode='x unified'
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay datos de timeline disponibles para este período.")
    
    st.markdown("---")
    
    # Top providers
    st.markdown("#### 🔌 Top Providers por Volumen")
    
    if 'providers' in metrics and metrics['providers']:
        df_prov = pd.DataFrame(metrics['providers'])
        df_prov = df_prov.sort_values('total_requests', ascending=False).head(5)
        
        fig = px.bar(
            df_prov,
            x='provider',
            y='total_requests',
            title="Top 5 Providers",
            labels={'provider': 'Provider', 'total_requests': 'Requests'},
            color='total_requests',
            color_continuous_scale=[[0, ACENTO], [1, '#8B5CF6']]
        )
        fig.update_layout(
            plot_bgcolor=FONDO_TARJETA,
            paper_bgcolor=FONDO_TARJETA,
            font_color=TEXTO,
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay datos de providers disponibles.")

# ====================================
# PESTAÑA 2: PROVIDERS
# ====================================
with tab2:
    st.markdown("### Análisis por Provider")
    
    if 'providers' in metrics and metrics['providers']:
        df_prov = pd.DataFrame(metrics['providers'])
        
        # Tabla resumen
        st.markdown("#### 📊 Resumen de Providers")
        
        # Formatear columnas
        display_df = df_prov[['provider', 'total_requests', 'avg_latency_ms', 'success_rate', 'total_tokens']].copy()
        display_df['success_rate'] = (display_df['success_rate'] * 100).round(1)
        display_df['avg_latency_ms'] = display_df['avg_latency_ms'].round(0)
        
        display_df.columns = ['Provider', 'Requests', 'Latencia (ms)', 'Éxito (%)', 'Tokens']
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        
        # Gráfica de latencia
        st.markdown("#### ⏱️ Latencia Promedio por Provider")
        
        fig = px.bar(
            df_prov,
            x='provider',
            y='avg_latency_ms',
            title="Latencia Promedio",
            labels={'provider': 'Provider', 'avg_latency_ms': 'Latencia (ms)'},
            color='avg_latency_ms',
            color_continuous_scale='Blues'
        )
        fig.update_layout(
            plot_bgcolor=FONDO_TARJETA,
            paper_bgcolor=FONDO_TARJETA,
            font_color=TEXTO
        )
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        
        # Gráfica de tasa de error
        st.markdown("#### ❌ Tasa de Error por Provider")
        
        df_prov['error_rate'] = 1 - df_prov['success_rate']
        
        fig = px.bar(
            df_prov,
            x='provider',
            y='error_rate',
            title="Tasa de Error por Provider",
            color='error_rate',
            color_continuous_scale='Reds',
            labels={'provider': 'Provider', 'error_rate': 'Tasa de Error'}
        )
        fig.update_yaxes(tickformat='.0%')
        fig.update_layout(
            plot_bgcolor=FONDO_TARJETA,
            paper_bgcolor=FONDO_TARJETA,
            font_color=TEXTO
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay datos de providers disponibles para este período.")

# ====================================
# PESTAÑA 3: PASOS
# ====================================
with tab3:
    st.markdown("### Análisis por Paso")
    
    if 'steps' in metrics and metrics['steps']:
        df_steps = pd.DataFrame(metrics['steps'])
        
        # Tabla resumen
        st.markdown("#### 🔄 Resumen de Pasos")
        
        display_df = df_steps[['step_name', 'total_requests', 'avg_latency_ms', 'success_rate']].copy()
        display_df['success_rate'] = (display_df['success_rate'] * 100).round(1)
        display_df['avg_latency_ms'] = display_df['avg_latency_ms'].round(0)
        
        display_df.columns = ['Paso', 'Requests', 'Latencia (ms)', 'Éxito (%)']
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        
        # Gráfica de distribución
        st.markdown("#### 📊 Distribución de Requests por Paso")
        
        fig = px.pie(
            df_steps,
            values='total_requests',
            names='step_name',
            title="Distribución de Uso"
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(
            plot_bgcolor=FONDO_TARJETA,
            paper_bgcolor=FONDO_TARJETA,
            font_color=TEXTO
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay datos de pasos disponibles para este período.")

# ====================================
# PESTAÑA 4: A/B TESTS
# ====================================
with tab4:
    st.markdown("### A/B Tests Activos")
    
    # Listar tests existentes
    tests = listar_tests_ab()
    
    if tests:
        st.markdown(f"**{len(tests)} test(s) activo(s)**")
        
        for test in tests:
            with st.expander(f"🧪 {test['nombre']} ({test['estado']})"):
                st.markdown(f"**Descripción:** {test.get('descripcion', 'Sin descripción')}")
                st.markdown(f"**Creado:** {test.get('fecha_inicio', 'N/A')}")
                
                if test.get('config'):
                    st.json(test['config'])
                
                # Botón para ver resultados
                if st.button(f"Ver Resultados", key=f"ver_{test['id']}"):
                    resultado = obtener_test_ab(test['id'])
                    if resultado:
                        st.success("Resultados del test:")
                        st.json(resultado)
    else:
        st.info("No hay tests A/B activos. Crea uno nuevo abajo.")
    
    st.markdown("---")
    
    # Crear nuevo test
    st.markdown("#### ➕ Crear Nuevo A/B Test")
    
    with st.form("nuevo_test"):
        test_nombre = st.text_input("Nombre del Test")
        test_desc = st.text_area("Descripción")
        
        col1, col2 = st.columns(2)
        with col1:
            variant_a = st.selectbox("Variante A (Control)", options=list(CHAINS.keys()))
        with col2:
            variant_b = st.selectbox("Variante B (Tratamiento)", options=list(CHAINS.keys()))
        
        trafico_pct = st.slider("% de tráfico para el test", 0, 100, 50)
        
        submitted = st.form_submit_button("Crear Test", type="primary")
        
        if submitted:
            if test_nombre:
                config = {
                    'variant_a': variant_a,
                    'variant_b': variant_b,
                    'trafico_pct': trafico_pct
                }
                test_id = crear_test_ab(test_nombre, variant_a, variant_b, config_dict=config)
                st.success(f"✅ Test creado con ID: {test_id}")
                st.rerun()
            else:
                st.error("El nombre del test es obligatorio.")

# ====================================
# PESTAÑA 5: SUGERENCIAS
# ====================================
with tab5:
    st.markdown("### 💡 Sugerencias de Optimización")
    
    st.markdown(
        md_html(f"""
        <div class="k-card">
            <div class="k-card__titulo">Motor de Sugerencias Inteligente</div>
            <p style="color:{TEXTO_SUAVE};font-size:14px;margin-top:8px;">
                El SuggestionEngine analiza patrones de uso, latencias y tasas de error
                para recomendar mejoras en la configuración del orquestador.
            </p>
        </div>
        """),
        unsafe_allow_html=True
    )
    
    # Generar sugerencias
    if st.button("🔍 Generar Sugerencias", type="primary"):
        with st.spinner("Analizando métricas..."):
            try:
                engine = SuggestionEngine()
                
                # Contexto de ejemplo
                context = {
                    'paso': 'generacion_historia',
                    'usuario_id': 'admin',
                    'historial_reciente': []
                }
                
                sugerencias = engine.generar_sugerencias(context)
                
                if sugerencias:
                    st.success(f"✅ {len(sugerencias)} sugerencia(s) generada(s)")
                    
                    for i, sug in enumerate(sugerencias, 1):
                        st.markdown(
                            md_html(f"""
                            <div class="k-card k-card--suave" style="margin-top:12px;">
                                <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
                                    <span style="font-size:20px;">💡</span>
                                    <span style="font-weight:700;color:{TEXTO};">{sug.get('titulo', f'Sugerencia {i}')}</span>
                                </div>
                                <p style="color:{TEXTO_SUAVE};font-size:14px;line-height:1.6;">
                                    {sug.get('descripcion', 'Sin descripción')}
                                </p>
                            </div>
                            """),
                            unsafe_allow_html=True
                        )
                else:
                    st.info("No se generaron sugerencias. Las métricas actuales están dentro de los rangos óptimos.")
                    
            except Exception as e:
                st.error(f"Error generando sugerencias: {e}")
    
    st.markdown("---")
    
    # Sugerencias estáticas (best practices)
    st.markdown("#### 📚 Mejores Prácticas")
    
    best_practices = [
        {
            'titulo': 'Monitoreo Continuo',
            'desc': 'Revisa las métricas cada 24-48h para detectar degradaciones tempranas.'
        },
        {
            'titulo': 'Balanceo de Carga',
            'desc': 'Distribuye el tráfico entre múltiples providers para evitar cuellos de botella.'
        },
        {
            'titulo': 'Caché Inteligente',
            'desc': 'Activa el cache_manager para reducir latencias en requests repetidos.'
        },
        {
            'titulo': 'Rate Limiting',
            'desc': 'Configura límites por usuario para proteger el presupuesto de la API.'
        }
    ]
    
    for bp in best_practices:
        st.markdown(
            md_html(f"""
            <div class="k-card" style="margin-top:10px;">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
                    <span style="font-size:18px;">✓</span>
                    <span style="font-weight:700;color:{TEXTO};font-size:15px;">{bp['titulo']}</span>
                </div>
                <p style="color:{TEXTO_SUAVE};font-size:13.5px;line-height:1.5;">
                    {bp['desc']}
                </p>
            </div>
            """),
            unsafe_allow_html=True
        )
