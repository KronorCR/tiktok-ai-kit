/**
 * app.js - Inicialización de la aplicación
 */

import { createSession, getSession } from './api.js';
import { getState, setState, getSessionId, setSessionId, setProject } from './state.js';
import { Paso0Inicio } from './pasos/paso0-inicio.js';

console.log('TikTok Historia Generator V2 - Loaded');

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

    // Renderizar Paso 0
    const paso0 = new Paso0Inicio(appContainer);
    paso0.render();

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

