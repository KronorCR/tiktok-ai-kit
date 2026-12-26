/**
 * app.js - Inicialización y navegación de la aplicación
 */

import { createSession, getSession } from './api.js';
import { getState, setState, getSessionId, setSessionId, setProject } from './state.js';
import { Paso0Inicio } from './pasos/paso0-inicio.js';

console.log('TikTok Historia Generator V2 - Loaded');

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
function mostrarPaso(numeroPaso) {
  // Ocultar todos los pasos
  document.querySelectorAll('[id^="paso"]').forEach(div => {
    div.style.display = 'none';
  });

  // Mostrar paso actual
  const pasoActual = document.getElementById(`paso${numeroPaso}-contenido`);
  if (pasoActual) {
    pasoActual.style.display = 'block';
  }

  // Cargar script del paso si es necesario
  cargarPaso(numeroPaso);
}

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
        await import('./pasos/paso1-estilo.js');
        window.paso1Cargado = true;
      }
      break;
    
    case 2:
      // Cargar Paso 2 (Versiones)
      if (!window.paso2Cargado) {
        await import('./pasos/paso2-versiones.js');
        window.paso2Cargado = true;
      }
      break;
    
    case 3:
      // Cargar Paso 3 (Desglose)
      if (!window.paso3Cargado) {
        await import('./pasos/paso3-desglose.js');
        window.paso3Cargado = true;
      }
      break;
    
    case 4:
      // Cargar Paso 4 (Personajes)
      if (!window.paso4Cargado) {
        await import('./pasos/paso4-personajes.js');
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
    // Verificar si existe sesión en estado local
    let sessionId = getSessionId();
    let proyecto = null;

    if (sessionId) {
      // Intentar cargar sesión existente
      try {
        const response = await getSession(sessionId);
        proyecto = response.proyecto;
        console.log('Sesión existente cargada:', sessionId);
      } catch (err) {
        console.warn('Sesión no encontrada, creando nueva:', err);
        sessionId = null;
      }
    }

    // Si no hay sesión válida, crear nueva
    if (!sessionId) {
      const response = await createSession({
        modo: null,
        idioma: 'es-419',
        duracion_s: 72,
        duracion_modo: 'largo',
        num_partes: 1
      });
      sessionId = response.session_id;
      proyecto = response.proyecto;
      
      // Guardar en estado local
      setSessionId(sessionId);
      setProject(proyecto);
      
      console.log('Nueva sesión creada:', sessionId);
    } else {
      // Actualizar estado local
      setProject(proyecto);
    }

    // Renderizar Paso 0 en su contenedor
    const paso0Container = document.getElementById('paso0-contenido');
    const paso0 = new Paso0Inicio(paso0Container);
    paso0.render();

    // Mostrar paso actual según URL
    const pasoActual = getPasoActual();
    mostrarPaso(pasoActual);

    // Escuchar cambios de URL (navegación)
    window.addEventListener('popstate', () => {
      const nuevoPaso = getPasoActual();
      mostrarPaso(nuevoPaso);
    });

  } catch (err) {
    console.error('Error inicializando app:', err);
    appContainer.innerHTML = `
      <div style="color: #721c24; background: #f8d7da; padding: 20px; border-radius: 8px; margin: 20px;">
        <h2>❌ Error de conexión</h2>
        <p>No se pudo conectar con el backend. Asegúrate de que FastAPI esté corriendo:</p>
        <pre style="background: white; padding: 10px; border-radius: 4px; margin-top: 10px;">.\\.venv\\Scripts\\uvicorn backend.main:app --reload --port 8000</pre>
        <p style="margin-top: 12px;">Error: ${err.message}</p>
      </div>
    `;
  }
}

// Iniciar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', init);

// Exportar para uso global
window.mostrarPaso = mostrarPaso;

