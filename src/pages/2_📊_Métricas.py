"""
Dashboard de métricas del orquestador LLM.
5 pestañas: Overview, Providers, Pasos, A/B Tests, Sugerencias.

Integrado como página múltiple de Streamlit en Railway.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from src.llm.metrics import obtener_metricas_periodo
from src.llm.suggestion_engine import SuggestionEngine
from src.llm.ab_testing import crear_test_ab, ejecutar_test_ab, listar_tests_ab, obtener_test_ab
from src.llm.config import CHAINS
from src.llm.types import LLMRequest
from src.db_cloud import get_conn as get_db_connection

st.set_page_config(
    page_title="Métricas Orquestador",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Métricas del Orquestador LLM")

# Selector de período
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
        metrics = obtener_metricas_periodo(dias=periodo)
    except Exception as e:
        st.error(f"Error cargando métricas: {e}")
        st.info("Asegúrate de haber ejecutado el schema SQL en Turso o SQLite local.")
        st.stop()

# ====================================
# PESTAÑA 1: OVERVIEW
# ====================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Overview",
    "🤖 Providers",
    "🔧 Pasos",
    "⚖️ Tests A/B",
    "💡 Sugerencias"
])

with tab1:
    st.header("Resumen General")
    
    # KPIs principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Llamadas",
            f"{metrics['total_calls']:,}",
            delta=None
        )
    
    with col2:
        tokens_m = metrics['total_tokens'] / 1_000_000 if metrics['total_tokens'] > 0 else 0
        st.metric(
            "Tokens Totales",
            f"{tokens_m:.1f}M",
            delta=None
        )
    
    with col3:
        latency_s = metrics['avg_latency_ms'] / 1000 if metrics['avg_latency_ms'] > 0 else 0
        st.metric(
            "Latencia Promedio",
            f"{latency_s:.1f}s",
            delta=None
        )
    
    with col4:
        st.metric(
            "Tasa de Éxito",
            f"{metrics['success_rate'] * 100:.1f}%",
            delta=None
        )
    
    if metrics['total_calls'] == 0:
        st.warning("No hay métricas registradas aún. Las métricas se capturan automáticamente en cada llamada LLM.")
        st.stop()
    
    # Gráfico de llamadas por día
    st.subheader("Actividad Diaria")
    if metrics['by_day']:
        df_days = pd.DataFrame(metrics['by_day'])
        fig = px.bar(
            df_days,
            x='day',
            y='calls',
            title="Llamadas por Día",
            labels={'day': 'Fecha', 'calls': 'Llamadas'}
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sin datos diarios")
    
    # Distribución por provider
    st.subheader("Distribución por Provider")
    if metrics['by_provider']:
        df_prov = pd.DataFrame(metrics['by_provider'])
        fig = px.pie(
            df_prov,
            names='provider',
            values='calls',
            title="% de Uso por Provider"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sin datos de providers")

# ====================================
# PESTAÑA 2: PROVIDERS
# ====================================
with tab2:
    st.header("Análisis por Provider")
    
    if not metrics['by_provider']:
        st.info("No hay métricas de providers")
    else:
        df_prov = pd.DataFrame(metrics['by_provider'])
        
        # Tabla de métricas
        st.dataframe(
            df_prov[[
                'provider', 'calls', 'tokens',
                'avg_latency_ms', 'success_rate', 'errors'
            ]].rename(columns={
                'provider': 'Provider',
                'calls': 'Llamadas',
                'tokens': 'Tokens',
                'avg_latency_ms': 'Latencia (ms)',
                'success_rate': 'Éxito %',
                'errors': 'Errores'
            }).style.format({
                'Latencia (ms)': '{:.0f}',
                'Éxito %': '{:.1%}',
                'Tokens': '{:,.0f}'
            }),
            use_container_width=True
        )
        
        # Gráfico de latencia
        st.subheader("Latencia Promedio")
        fig = px.bar(
            df_prov,
            x='provider',
            y='avg_latency_ms',
            title="Latencia Promedio por Provider (ms)",
            color='avg_latency_ms',
            color_continuous_scale='RdYlGn_r',
            labels={'provider': 'Provider', 'avg_latency_ms': 'Latencia (ms)'}
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Gráfico de errores
        st.subheader("Tasa de Error")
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
        fig.update_yaxis(tickformat='.0%')
        st.plotly_chart(fig, use_container_width=True)

# ====================================
# PESTAÑA 3: PASOS
# ====================================
with tab3:
    st.header("Análisis por Paso")
    
    if not metrics['by_step']:
        st.info("No hay métricas de pasos")
    else:
        df_steps = pd.DataFrame(metrics['by_step'])
        
        # Tabla agrupada por paso
        st.subheader("Métricas por Paso")
        
        for step_name in df_steps['step_name'].unique():
            with st.expander(f"📋 {step_name}", expanded=False):
                step_data = df_steps[df_steps['step_name'] == step_name]
                
                # Mostrar cadena configurada
                chain_actual = CHAINS.get(step_name, [])
                if chain_actual:
                    st.caption(f"**Cadena configurada:** {' → '.join(chain_actual)}")
                
                # Métricas
                st.dataframe(
                    step_data[[
                        'most_used_provider', 'calls', 'tokens', 'avg_latency_ms'
                    ]].rename(columns={
                        'most_used_provider': 'Provider Usado',
                        'calls': 'Llamadas',
                        'tokens': 'Tokens',
                        'avg_latency_ms': 'Latencia (ms)'
                    }).style.format({
                        'Latencia (ms)': '{:.0f}',
                        'Tokens': '{:,.0f}'
                    }),
                    use_container_width=True
                )

# ====================================
# PESTAÑA 4: TESTS A/B
# ====================================
with tab4:
    st.header("⚖️ Tests A/B")
    
    st.info(
        "Compara dos cadenas de fallback diferentes con el mismo prompt. "
        "El ganador se determina por: 1) Tasa de éxito, 2) Latencia, 3) Uso de tokens."
    )
    
    # Crear nuevo test
    with st.expander("➕ Crear Nuevo Test A/B"):
        with st.form("new_ab_test"):
            test_name = st.text_input("Nombre del test", "Test Historia Gemini vs DeepSeek")
            step_name = st.selectbox("Paso a evaluar", list(CHAINS.keys()))
            
            col1, col2 = st.columns(2)
            with col1:
                st.caption("Cadena A")
                available_providers = ["gemini", "deepseek", "cohere"]
                chain_a = st.multiselect(
                    "Providers (en orden)",
                    available_providers,
                    default=["gemini", "cohere"],
                    key="chain_a"
                )
            
            with col2:
                st.caption("Cadena B")
                chain_b = st.multiselect(
                    "Providers (en orden)",
                    available_providers,
                    default=["deepseek", "gemini"],
                    key="chain_b"
                )
            
            prompt_test = st.text_area(
                "Prompt de prueba",
                "Genera una historia de suspenso de 60 segundos sobre un detective en un caso difícil"
            )
            
            num_runs = st.slider("Número de ejecuciones por cadena", 3, 10, 5)
            
            submitted = st.form_submit_button("🚀 Crear Test (sin ejecutar aún)")
            
            if submitted:
                if len(chain_a) < 1 or len(chain_b) < 1:
                    st.error("Cada cadena debe tener al menos 1 provider")
                else:
                    try:
                        # Crear test
                        test_id = crear_test_ab(
                            test_name=test_name,
                            step_name=step_name,
                            chain_a=chain_a,
                            chain_b=chain_b,
                            prompt=prompt_test,
                            num_runs=num_runs
                        )
                        
                        st.success(f"✅ Test creado con ID: {test_id}")
                        st.info("⚠️ Ejecutar el test consume tokens. Usa la sección 'Ejecutar Test' abajo.")
                        
                    except Exception as e:
                        st.error(f"Error creando test: {e}")
    
    # Historial de tests
    st.subheader("📜 Historial de Tests")
    
    try:
        tests = listar_tests_ab(limit=20)
        
        if not tests:
            st.info("No hay tests A/B registrados aún")
        else:
            for test in tests:
                status_icon = "✅" if test['completed'] else "⏳"
                
                with st.expander(f"{status_icon} {test['test_name']} (ID: {test['id']})"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.caption("**Paso:**")
                        st.write(test['step_name'])
                        st.caption("**Cadena A:**")
                        st.code(' → '.join(eval(test['chain_a'])))
                    
                    with col2:
                        st.caption("**Cadena B:**")
                        st.code(' → '.join(eval(test['chain_b'])))
                        st.caption("**Runs:**")
                        st.write(test['num_runs'])
                    
                    with col3:
                        st.caption("**Creado:**")
                        st.write(test['created_at'][:10])
                        
                        if test['completed']:
                            st.caption("**Ganador:**")
                            winner_label = {
                                'chain_a': '🏆 Cadena A',
                                'chain_b': '🏆 Cadena B',
                                'tie': '🤝 Empate'
                            }.get(test['winner'], test['winner'])
                            st.write(winner_label)
                    
                    if test['completed']:
                        st.divider()
                        st.caption("**Métricas Cadena A:**")
                        st.json(test['metrics_a'])
                        st.caption("**Métricas Cadena B:**")
                        st.json(test['metrics_b'])
                    else:
                        st.warning("⚠️ Test pendiente de ejecución. Ejecutar consume tokens.")
                        
                        # Botón para ejecutar
                        if st.button(f"▶️ Ejecutar Test {test['id']}", key=f"exec_{test['id']}"):
                            st.info("⏳ Ejecutando test... (esto puede tardar 1-2 min)")
                            
                            # TODO: Construir LLMRequest correcto según step_name
                            # Por ahora, placeholder
                            st.error("Funcionalidad de ejecución desde dashboard pendiente de implementar. "
                                   "Ejecutar desde código con ejecutar_test_ab(test_id, request)")
    
    except Exception as e:
        st.error(f"Error listando tests: {e}")

# ====================================
# PESTAÑA 5: SUGERENCIAS
# ====================================
with tab5:
    st.header("💡 Sugerencias de Optimización")
    
    st.info(
        "El sistema combina reglas automáticas + análisis LLM para sugerir mejoras. "
        "Las sugerencias aplicadas entrenan al sistema para volverse más inteligente."
    )
    
    # Generar sugerencias
    with st.spinner("Analizando métricas..."):
        try:
            engine = SuggestionEngine()
            suggestions = engine.generar_sugerencias(metrics)
        except Exception as e:
            st.error(f"Error generando sugerencias: {e}")
            suggestions = []
    
    if not suggestions:
        st.success("🎉 No hay sugerencias. ¡Tu configuración está óptima!")
    else:
        # Mostrar sugerencias
        for i, sug in enumerate(suggestions):
            icon = {
                'high': '🔴',
                'medium': '🟡',
                'low': '🟢'
            }[sug.priority]
            
            with st.expander(
                f"{icon} {sug.text}",
                expanded=(sug.priority == 'high')
            ):
                st.markdown(f"**Por qué:** {sug.reasoning}")
                st.markdown(f"**Impacto:** {sug.impact}")
                
                source_label = '🤖 Regla automática' if sug.source == 'rule' else '✨ Análisis LLM'
                st.caption(
                    f"Fuente: {source_label} "
                    f"(confianza: {sug.confidence * 100:.0f}%)"
                )
                
                if sug.code_change:
                    st.code(sug.code_change, language="python")
                
                col1, col2, col3 = st.columns(3)
                
                if col1.button("✅ Aplicar", key=f"apply_{i}"):
                    engine.registrar_feedback(sug.id, sug.rule_id, 'applied', metrics)
                    st.success("Registrado! Copia el código arriba a src/llm/config.py")
                
                if col2.button("❌ Rechazar", key=f"dismiss_{i}"):
                    engine.registrar_feedback(sug.id, sug.rule_id, 'dismissed')
                    st.info("Sugerencia descartada")
                
                if col3.button("👍 Útil", key=f"helpful_{i}"):
                    engine.registrar_feedback(sug.id, sug.rule_id, 'helpful')
                    st.info("Gracias por el feedback!")
    
    # Botón análisis profundo
    st.divider()
    if st.button("🧠 Análisis Profundo con IA", type="primary"):
        with st.spinner("Consultando LLM analista... (puede tardar 10-15s)"):
            try:
                # Forzar trigger LLM
                llm_suggestions = engine._call_llm_analyst(metrics, suggestions)
                
                if llm_suggestions:
                    st.success(f"✅ {len(llm_suggestions)} sugerencias adicionales del LLM:")
                    for s in llm_suggestions:
                        st.markdown(f"**{s.text}**")
                        st.write(f"_{s.reasoning}_")
                        st.caption(f"Impacto: {s.impact}")
                        st.divider()
                    
                    st.info("🔄 Recarga la página para ver todas las sugerencias actualizadas")
                else:
                    st.info("El LLM no generó sugerencias adicionales a las reglas automáticas")
            except Exception as e:
                st.error(f"Error en análisis LLM: {e}")
    
    # Historial LLM
    with st.expander("📜 Historial de Análisis LLM"):
        try:
            db = get_db_connection()
            
            history = db.execute("""
                SELECT created_at, trigger_reason, suggestions
                FROM llm_suggestions
                ORDER BY created_at DESC
                LIMIT 10
            """).fetchall()
            
            if not history:
                st.info("Sin historial de análisis LLM")
            else:
                for h in history:
                    st.caption(f"**{h['created_at'][:19]}** - {h['trigger_reason']}")
                    try:
                        import json
                        sugs = json.loads(h['suggestions'])
                        st.json(sugs)
                    except:
                        st.text(h['suggestions'])
                    st.divider()
        except Exception as e:
            st.error(f"Error leyendo historial: {e}")
