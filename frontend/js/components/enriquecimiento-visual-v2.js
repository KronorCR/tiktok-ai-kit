/**
 * Componente: Enriquecimiento Visual
 * 
 * Muestra sección para enriquecer ficha_maestra con análisis visual de frames.
 * Similar al diseño híbrido de Streamlit pero en HTML/CSS/JS.
 */

import { enriquecerFichaStream, getEnriquecimientoStatus } from '../api/enriquecimiento.js';
import { getState, updateState } from '../state.js';

/**
 * Renderizar sección de enriquecimiento visual en Paso 2
 * 
 * @param {HTMLElement} container - Contenedor donde renderizar
 */
export async function renderSeccionEnriquecimiento(container) {
    console.log('🎬 [DEBUG] renderSeccionEnriquecimiento() llamado');
    
    const state = getState();
    const sessionId = state.sessionId;
    const proyecto = state.proyecto;
    console.log('🔍 [DEBUG] Proyecto completo:', JSON.stringify(proyecto, null, 2));
    const enriquecimientoStats = proyecto?.enriquecimiento_stats;
    
    console.log('📊 [DEBUG] Estado:', {
        sessionId: !!sessionId,
        proyecto: !!proyecto,
        enriquecimientoStats: !!enriquecimientoStats,
        numFrames: proyecto?.frames?.length || 0
    });
    
    // Limpiar container
    container.innerHTML = '';
    
    // Crear sección
    const seccion = document.createElement('div');
    seccion.className = 'enriquecimiento-visual';
    seccion.innerHTML = `
        <div class="divider"></div>
        <h3>🎨 Enriquecimiento Visual (Opcional)</h3>
    `;
    
    if (enriquecimientoStats) {
        // Ya enriquecida
        seccion.innerHTML += `
            <div class="alert alert-success">
                ✅ <strong>Ficha ya enriquecida:</strong> ${enriquecimientoStats.campos_agregados} detalles agregados
                (${enriquecimientoStats.personajes_enriquecidos} personajes,
                ${enriquecimientoStats.escenarios_enriquecidos} escenarios)
                en ${(enriquecimientoStats.tiempo_total_s || enriquecimientoStats.tiempo_s || 0).toFixed(1)}s
            </div>
            <div class="btn-group">
                <button id="btn-reenriquecer" class="btn btn-secondary">
                    🔄 Re-enriquecer
                </button>
            </div>
        `;
    } else {
        // Disponible para enriquecer
        const numFrames = proyecto?.frames?.length || 0;
        
        seccion.innerHTML += `
            <div class="alert alert-info">
                <p>Analiza frames del video con <strong>Gemini Vision</strong> para agregar:</p>
                <ul>
                    <li>🎨 Colores exactos en formato hex (#RRGGBB)</li>
                    <li>🧱 Texturas con rugosidad y materiales</li>
                    <li>💡 Iluminación en grados Kelvin</li>
                    <li>📏 Dimensiones con unidades (cm, m)</li>
                </ul>
                <p><strong>Métricas:</strong> +300% especificidad, &lt;90s ejecución, <strong>${numFrames} frames</strong> disponibles</p>
            </div>
            
            ${numFrames === 0 ? `
                <div class="alert alert-warning">
                    ⚠️ No hay frames disponibles para analizar. Vuelve a Paso 0 y selecciona un video.
                </div>
            ` : `
                <button id="btn-enriquecer" class="btn btn-primary btn-block">
                    ✨ Enriquecer ficha con análisis visual
                </button>
                <div id="progress-container" class="progress-container" style="display: none;">
                    <div class="progress-bar">
                        <div id="progress-bar-fill" class="progress-bar-fill" style="width: 0%"></div>
                    </div>
                    <p id="progress-text" class="progress-text"></p>
                </div>
            `}
        `;
    }
    
    container.appendChild(seccion);
    
    console.log('🔍 [DEBUG] Sección de enriquecimiento agregada al DOM');
    
    // ✅ FIX: Usar setTimeout(0) para esperar el próximo tick del event loop
    // Esto asegura que el navegador haya renderizado completamente el DOM
    setTimeout(() => {
        const btnEnriquecer = document.getElementById('btn-enriquecer');
        const btnReenriquecer = document.getElementById('btn-reenriquecer');
        
        console.log('🔍 [DEBUG] Botones encontrados (después de setTimeout):', {
            btnEnriquecer: !!btnEnriquecer,
            btnReenriquecer: !!btnReenriquecer
        });
        
        if (btnEnriquecer) {
            console.log('✅ [DEBUG] Agregando event listener al botón enriquecer');
            btnEnriquecer.addEventListener('click', () => {
                console.log('🖱️ [DEBUG] Click detectado en botón enriquecer');
                ejecutarEnriquecimiento();
            });
        } else {
            console.error('❌ [DEBUG] Botón enriquecer NO encontrado en DOM');
        }
        
        if (btnReenriquecer) {
            console.log('✅ [DEBUG] Agregando event listener al botón reenriquecer');
            btnReenriquecer.addEventListener('click', () => {
                console.log('🖱️ [DEBUG] Click detectado en botón reenriquecer');
                ejecutarEnriquecimiento();
            });
        }
    }, 0);
}

/**
 * Ejecutar enriquecimiento con progreso en tiempo real
 */
function ejecutarEnriquecimiento() {
    console.log('🎯 ejecutarEnriquecimiento() llamado');
    
    // Obtener botón y dar feedback INMEDIATO
    const btnEnriquecer = document.getElementById('btn-enriquecer');
    const progressContainer = document.getElementById('progress-container');
    
    if (btnEnriquecer) {
        console.log('✅ Botón encontrado, cambiando estado...');
        btnEnriquecer.disabled = true;
        btnEnriquecer.setAttribute('aria-busy', 'true');
        btnEnriquecer.innerHTML = `
            <span class="spinner" aria-hidden="true"></span>
            <span>Verificando datos...</span>
        `;
        btnEnriquecer.classList.add('loading');
    } else {
        console.error('❌ Botón no encontrado!');
    }
    
    // Validar datos
    const state = getState();
    const sessionId = state.sessionId;
    const proyecto = state.proyecto;
    console.log('🔍 [DEBUG] Proyecto completo:', JSON.stringify(proyecto, null, 2));
    const fichaMaestra = proyecto?.ficha_maestra;
    const videoId = proyecto?.video_id || proyecto?.run_id || proyecto?.video_referencia;
    
    console.log('🔍 [DEBUG] Valores individuales:', {
        'proyecto?.video_id': proyecto?.video_id,
        'proyecto?.run_id': proyecto?.run_id,
        'proyecto?.video_referencia': proyecto?.video_referencia,
        'videoId final': videoId
    });
    
    console.log('📊 Validación:', { sessionId: !!sessionId, fichaMaestra: !!fichaMaestra, videoId: !!videoId });
    
    if (!sessionId || !fichaMaestra || !videoId) {
        console.error('❌ Faltan datos');
        mostrarError('⚠️ Faltan datos: Necesitas estar en Paso 2 con una ficha generada');
        
        if (btnEnriquecer) {
            btnEnriquecer.disabled = false;
            btnEnriquecer.setAttribute('aria-busy', 'false');
            btnEnriquecer.classList.remove('loading');
            btnEnriquecer.innerHTML = '✨ Enriquecer ficha con análisis visual';
        }
        return;
    }
    
    console.log('✅ Datos OK, iniciando enriquecimiento...');
    
    if (btnEnriquecer) {
        btnEnriquecer.innerHTML = `
            <span class="spinner" aria-hidden="true"></span>
            <span>Iniciando enriquecimiento...</span>
        `;
    }
    
    const progressBarFill = document.getElementById('progress-bar-fill');
    const progressText = document.getElementById('progress-text');
    
    if (progressContainer) progressContainer.style.display = 'block';
    
    // Iniciar enriquecimiento con SSE
    enriquecerFichaStream(sessionId, fichaMaestra, videoId, {
        onProgress: (progreso, detalle) => {
            if (progressBarFill) {
                progressBarFill.style.width = `${progreso * 100}%`;
            }
            if (progressText) {
                progressText.textContent = detalle;
            }
        },
        
        onComplete: (fichaEnriquecida, stats) => {
            console.log('📊 [DEBUG] onComplete llamado');
            console.log('📊 [DEBUG] stats:', stats);
            
            // Si enriquecimiento falló (0 campos), mostrar error específico
            if (stats && stats.campos_agregados === 0 && stats.llamadas_llm === 0) {
                console.error('⚠️ Enriquecimiento completó pero NO se agregaron datos');
                console.error('⚠️ Esto indica que las llamadas a Gemini Vision fallaron');
                
                if (btnEnriquecer) {
                    btnEnriquecer.disabled = false;
                    btnEnriquecer.setAttribute('aria-busy', 'false');
                    btnEnriquecer.classList.remove('loading');
                    btnEnriquecer.innerHTML = '✨ Enriquecer ficha con análisis visual';
                }
                
                if (progressContainer) progressContainer.style.display = 'none';
                
                mostrarError(
                    '❌ El enriquecimiento completó pero no agregó datos. ' +
                    'Revisa los logs del servidor backend para ver errores de Gemini Vision API.'
                );
                return;
            }
            
            proyecto.ficha_maestra = fichaEnriquecida;
            proyecto.enriquecimiento_stats = stats;
            updateState({ proyecto });
            
            actualizarSesion(sessionId, proyecto);
            
            if (btnEnriquecer) {
                btnEnriiquecedor.setAttribute('aria-busy', 'false');
                btnEnriquecer.classList.remove('loading');
            }
            
            if (progressContainer) progressContainer.style.display = 'none';
            
            if (!stats || typeof stats !== 'object') {
                console.warn('⚠️  [DEBUG] stats inválido, usando valores por defecto');
                mostrarExito('✅ Enriquecimiento completado (sin estadísticas)');
                const container = document.querySelector('.enriquecimiento-visual')?.parentElement;
                if (container) {
                    renderSeccionEnriquecimiento(container);
                }
                return;
            }
            
            const tiempoS = stats.tiempo_total_s || stats.tiempo_s || 0;
            const framesUsados = stats.frames_analizados || stats.frames_usados || 0;
            const llamadasLLM = stats.llamadas_llm || 0;
            
            mostrarExito(
                `✅ Enriquecimiento completado: ${stats.campos_agregados || 0} campos agregados ` +
                `(${stats.personajes_enriquecidos || 0} personajes, ${stats.escenarios_enriquecidos || 0} escenarios) ` +
                `en ${tiempoS.toFixed(1)}s usando ${framesUsados} frames (${llamadasLLM} llamadas LLM)`
            );
            
            const container = document.querySelector('.enriquecimiento-visual')?.parentElement;
            if (container) {
                renderSeccionEnriquecimiento(container);
            }
        },
        
        onError: (error) => {
            if (btnEnriquecer) {
                btnEnriquecer.disabled = false;
                btnEnriquecer.setAttribute('aria-busy', 'false');
                btnEnriquecer.classList.remove('loading');
                btnEnriquecer.innerHTML = '✨ Enriquecer ficha con análisis visual';
            }
            
            if (progressContainer) progressContainer.style.display = 'none';
            
            mostrarError(`❌ Error al enriquecer ficha: ${error}`);
        }
    });
}

async function actualizarSesion(sessionId, proyecto) {
    try {
        const response = await fetch(`/api/session/${sessionId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ proyecto })
        });
        
        if (!response.ok) {
            console.error('Error actualizando sesión');
        }
    } catch (err) {
        console.error('Error actualizando sesión:', err);
    }
}

function mostrarExito(mensaje) {
    const alert = document.createElement('div');
    alert.className = 'alert alert-success alert-dismissible';
    alert.innerHTML = `
        ${mensaje}
        <button class="btn-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    const container = document.querySelector('.enriquecimiento-visual');
    if (container) {
        container.insertBefore(alert, container.firstChild);
        setTimeout(() => alert.remove(), 5000);
    }
}

function mostrarError(mensaje) {
    const alert = document.createElement('div');
    alert.className = 'alert alert-error alert-dismissible';
    alert.innerHTML = `
        ${mensaje}
        <button class="btn-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    const container = document.querySelector('.enriquecimiento-visual');
    if (container) {
        container.insertBefore(alert, container.firstChild);
    }
}
