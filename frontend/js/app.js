/**
 * app.js - Inicialización y navegación de la aplicación
 * Replica la estructura de app_v2.py con 8 pasos
 */

import { createSession, getSession } from './api.js';
import { getState, setState, getSessionId, setSessionId, setProject, getProject } from './state.js';
import { Paso0Inicio } from './pasos/paso0-inicio.js';
import { renderSidebar } from './components/sidebar.js';
import { renderBannerPaso } from './components/banner-paso.js';

console.log('TikTok Historia Generator V2 - Loaded');

// Definición de los 9 pasos (replica PASOS_FLUJO de constants.py)
const PASOS_FLUJO = [
  { id: 'inicio', numero: 0, nombre: 'Inicio', corto: '0. Inicio' },
  { id: 'estilo', numero: 1, nombre: 'Estilo', corto: '1. Estilo' },
  { id: 'historia', numero: 2, nombre: 'Historia', corto: '2. Historia' },
  { id: 'desglose', numero: 3, nombre: 'Desglose', corto: '3. Desglose' },
  { id: 'personajes', numero: 4, nombre: 'Personajes', corto: '4. Personajes' },
  { id: 'escenarios', numero: 5, nombre: 'Escenarios', corto: '5. Escenarios' },
  { id: 'animacion', numero: 6, nombre: 'Animación', corto: '6. Animación' },
  { id: 'titulo_portada', numero: 7, nombre: 'Títulos', corto: '7. Títulos' },
  { id: 'publicacion', numero: 8, nombre: 'Publicación', corto: '8. Publicación' }
];

/**
 * Renderizar barra de progreso superior (replica _render_barra_progreso)
 */
function renderBarraProgreso() {
  const barraContainer = document.getElementById('progress-bar');
  if (!barraContainer) return;
  
  const proyecto = getProject() || {};
  const pasoActual = proyecto.paso_actual || 'inicio';
  const pasosCompletos = new Set(proyecto.pasos_completos || []);
  
  barraContainer.innerHTML = '';
  
  PASOS_FLUJO.forEach(paso => {
    const esActual = paso.id === pasoActual;
    const esCompleto = pasosCompletos.has(paso.id);
    // TODO: implementar paso_desbloqueado cuando tengamos la lógica
    const desbloqueado = true; // Por ahora todos desbloqueados
    
    let clase = 'k-nav';
    let numTexto = paso.numero.toString();
    let estadoTexto = 'Disponible';
    
    if (esActual && esCompleto) {
      clase = 'k-nav k-nav--done';
      numTexto = '✓';
      estadoTexto = 'Listo';
    } else if (esActual) {
      clase = 'k-nav k-nav--active';
      estadoTexto = 'En curso';
    } else if (esCompleto) {
      clase = 'k-nav k-nav--done';
      numTexto = '✓';
      estadoTexto = 'Listo';
    } else if (!desbloqueado) {
      clase = 'k-nav k-nav--pend';
      estadoTexto = '🔒';
    }
    
    const etiqueta = paso.corto.includes('. ') 
      ? paso.corto.split('. ')[1] 
      : paso.nombre;
    
    const stepItem = document.createElement('div');
    stepItem.className = 'step-item';
    stepItem.innerHTML = `
      <div class="${clase}">
        <div class="k-nav__num">${numTexto}</div>
        <div class="k-nav__label">${etiqueta}</div>
        <div class="k-nav__estado">${estadoTexto}</div>
      </div>
      <button class="step-btn" 
              data-paso="${paso.numero}"
              ${!desbloqueado || esActual ? 'disabled' : ''}>
        ${esActual ? 'Aquí' : 'Ir'}
      </button>
    `;
    
    barraContainer.appendChild(stepItem);
    
    // Event listener para navegación
    const btn = stepItem.querySelector('.step-btn');
    btn.addEventListener('click', async () => {
      if (!btn.disabled) {
        await mostrarPaso(paso.numero);
      }
    });
  });
}

/**
 * Obtener paso actual desde URL
 */
function getPasoActual() {
  const urlParams = new URLSearchParams(window.location.search);
  return parseInt(urlParams.get('paso') || '0');
}

/**
 * Mostrar paso específico
 */
async function mostrarPaso(numeroPaso) {
  // Ocultar todos los pasos
  document.querySelectorAll('[id^="paso"]').forEach(div => {
    div.style.display = 'none';
  });

  // Mostrar paso actual
  const pasoActual = document.getElementById(`paso${numeroPaso}-contenido`);
  if (pasoActual) {
    pasoActual.style.display = 'block';
  }

  // Actualizar proyecto.paso_actual
  const proyecto = getProject() || {};
  const pasoId = PASOS_FLUJO[numeroPaso]?.id || 'inicio';
  proyecto.paso_actual = pasoId;
  setProject(proyecto);

  // Renderizar banner de paso
  const bannerContainer = document.getElementById('banner-paso');
  if (bannerContainer) {
    bannerContainer.innerHTML = renderBannerPaso(pasoId);
  }

  // Re-renderizar barra de progreso y sidebar
  renderBarraProgreso();
  await renderSidebar();

  // Cargar script del paso si es necesario
  cargarPaso(numeroPaso);
}

// Exponer globalmente para que los pasos puedan llamarlo
window.mostrarPaso = mostrarPaso;

/**
 * Cargar dinámicamente el script del paso
 */
async function cargarPaso(numeroPaso) {
  switch(numeroPaso) {
    case 0:
      // Paso 0 ya se carga en init()
      break;
    
    case 1:
      // Cargar Paso 1 (Estilo)
      if (!window.paso1Cargado) {
        const { Paso1Estilo } = await import('./pasos/paso1-estilo.js');
        const paso1Container = document.getElementById('paso1-contenido');
        const paso1 = new Paso1Estilo(paso1Container);
        await paso1.render();
        window.paso1Cargado = true;
      }
      break;
    
    case 2:
      // Cargar Paso 2 (Versiones/Historia)
      if (!window.paso2Cargado) {
        // Cache-bust: agregar timestamp para forzar recarga
        const timestamp = Date.now();
        const { Paso2Versiones } = await import(`./pasos/paso2-versiones.js?v=${timestamp}`);
        const paso2Container = document.getElementById('paso2-contenido');
        const paso2 = new Paso2Versiones(paso2Container);
        await paso2.render();
        window.paso2Cargado = true;
      }
      break;
    
    case 3:
      // Cargar Paso 3 (Desglose)
      if (!window.paso3Cargado) {
        const timestamp = Date.now();
        const { Paso3Desglose } = await import(`./pasos/paso3-desglose.js?v=${timestamp}`);
        const paso3Container = document.getElementById('paso3-contenido');
        const paso3 = new Paso3Desglose(paso3Container);
        await paso3.render();
        window.paso3Cargado = true;
      }
      break;
    
    case 4:
      // Cargar Paso 4 (Personajes)
      if (!window.paso4Cargado) {
        const timestamp = Date.now();
        const { Paso4Personajes } = await import(`./pasos/paso4-personajes.js?v=${timestamp}`);
        const paso4Container = document.getElementById('paso4-contenido');
        const paso4 = new Paso4Personajes(paso4Container);
        await paso4.render();
        window.paso4Cargado = true;
      }
      break;
    
    default:
      console.warn('Paso no reconocido:', numeroPaso);
  }
}

/**
 * Inicializar aplicación
 */
async function init() {
  const appContainer = document.getElementById('app');
  
  try {
    // LÓGICA REPLICADA DE app_v2.py:
    // SIEMPRE crear proyecto nuevo al inicio
    // El usuario puede cargar sesión existente desde el sidebar
    
    console.log('Creando nueva sesión...');
    const response = await createSession({
      modo: null,
      idioma: 'es-419',
      duracion_s: 72,
      duracion_modo: 'largo',
      num_partes: 1,
      paso_actual: 'inicio',
      pasos_completos: []
    });
    
    const sessionId = response.session_id;
    const proyecto = response.proyecto;
    
    // Guardar en estado local
    setSessionId(sessionId);
    setProject(proyecto);
    
    console.log('Nueva sesión creada:', sessionId);

    // Renderizar barra de progreso y sidebar
    renderBarraProgreso();
    await renderSidebar();

    // Renderizar Paso 0 en su contenedor
    const paso0Container = document.getElementById('paso0-contenido');
    const paso0 = new Paso0Inicio(paso0Container);
    paso0.render();

    // Mostrar paso actual según URL o proyecto
    const urlParams = new URLSearchParams(window.location.search);
    const pasoUrl = parseInt(urlParams.get('paso') || '0');
    const pasoActualId = proyecto.paso_actual || 'inicio';
    const pasoActualNum = PASOS_FLUJO.findIndex(p => p.id === pasoActualId);
    
    mostrarPaso(pasoUrl || pasoActualNum || 0);

    // Escuchar cambios de URL (navegación)
    window.addEventListener('popstate', async () => {
      const urlParams = new URLSearchParams(window.location.search);
      const nuevoPaso = parseInt(urlParams.get('paso') || '0');
      await mostrarPaso(nuevoPaso);
    });

  } catch (err) {
    console.error('Error inicializando app:', err);
    appContainer.innerHTML = `
      <div style="color: #FB7185; background: rgba(251,113,133,0.15); padding: 20px; border-radius: 12px; margin: 20px; border: 1px solid #FB7185;">
        <h2>❌ Error de conexión</h2>
        <p>No se pudo conectar con el backend. Asegúrate de que FastAPI esté corriendo:</p>
        <pre style="background: var(--k-ink-deep); padding: 10px; border-radius: 8px; margin-top: 10px; color: var(--k-text);">.\\.venv\\Scripts\\uvicorn backend.main:app --reload --port 8000</pre>
        <p style="margin-top: 12px;">Error: ${err.message}</p>
      </div>
    `;
  }
}

// Iniciar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', init);

// Exportar para uso global
window.mostrarPaso = mostrarPaso;

