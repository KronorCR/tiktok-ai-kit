/**
 * Sidebar - Réplica exacta de src/ui/sidebar.py
 */

import { getProject, setProject, getSessionId, setSessionId } from '../state.js';
import { createSession, getSession } from '../api.js';

const PASOS_META = [
  { id: "inicio", num: "0", label: "Inicio" },
  { id: "estilo", num: "1", label: "Estilo" },
  { id: "historia", num: "2", label: "Historia" },
  { id: "desglose", num: "3", label: "Desglose" },
  { id: "personajes", num: "4", label: "Personajes" },
  { id: "escenarios", num: "5", label: "Escenarios" },
  { id: "animacion", num: "6", label: "Animación" },
  { id: "titulo_portada", num: "7", label: "Títulos" },
  { id: "publicacion", num: "8", label: "Publicación" }
];

function generarStepperHTML(pasoActual, pasosCompletos) {
  const items = [];
  
  for (let i = 0; i < PASOS_META.length; i++) {
    const p = PASOS_META[i];
    const esDone = pasosCompletos.includes(p.id);
    const esActive = p.id === pasoActual;
    
    let clsStep = 'k-step';
    if (esDone) clsStep += ' k-step--done';
    if (esActive) clsStep += ' k-step--active';
    
    let clsDot = 'k-step-dot';
    let dotTxt = p.num;
    
    if (esDone) {
      clsDot += ' k-step-dot--done';
      dotTxt = '✓';
    } else if (esActive) {
      clsDot += ' k-step-dot--active';
    } else {
      clsDot += ' k-step-dot--pend';
    }
    
    const item = `
      <div class="${clsStep}">
        <div class="${clsDot}">${dotTxt}</div>
        <div class="k-step-label">${p.label}</div>
      </div>
    `;
    items.push(item);
    
    // Conector entre pasos
    if (i < PASOS_META.length - 1) {
      const connCls = esDone ? 'k-step-conn--done' : '';
      items.push(`<div class="k-step-conn ${connCls}"></div>`);
    }
  }
  
  return `<div class="k-stepper">${items.join('')}</div>`;
}

export async function renderSidebar() {
  const sidebar = document.getElementById('sidebar');
  if (!sidebar) return;
  
  const proyecto = getProject();
  const pasoActual = proyecto.paso_actual || 'inicio';
  const pasosCompletos = proyecto.pasos_completos || [];
  const modo = proyecto.modo || '';
  
  const modoLegible = {
    'nueva_historia': 'Nueva historia',
    'remake': 'Remake',
    'segunda_parte': 'Segunda parte'
  }[modo] || 'Nuevo';
  
  const completados = pasosCompletos.length;
  const total = PASOS_META.length;
  
  // Header
  const headerHTML = `
    <div class="k-sb-header">
      <div class="k-logo">
        <div class="k-logo-icon">🎬</div>
        TikTok AI Kit
      </div>
      <div class="k-sb-meta">Modo: <b>${modoLegible}</b></div>
      <span class="k-sb-status" style="color:var(--k-text-soft,#A3B1C6)">💾 Modo local</span>
    </div>
  `;
  
  // Stepper
  const stepperHTML = generarStepperHTML(pasoActual, pasosCompletos);
  
  // Badge de enriquecimiento visual
  let badgeEnriquecimiento = '';
  if (proyecto.ficha_maestra) {
    const enriquecido = proyecto.ficha_maestra_enriquecida || false;
    if (enriquecido) {
      badgeEnriquecimiento = `
        <div class="k-badge k-badge--success">
          <span class="k-badge-icon">✨</span>
          <span class="k-badge-text">Ficha enriquecida con Gemini Vision</span>
        </div>
      `;
    } else {
      badgeEnriquecimiento = `
        <div class="k-badge k-badge--info">
          <span class="k-badge-icon">💡</span>
          <span class="k-badge-text">Enriquecimiento visual disponible</span>
        </div>
      `;
    }
  }
  
  // Resumen
  const resumenHTML = `
    <div class="k-pill k-pill--info">${completados} / ${total} pasos completos</div>
    <div class="k-chips">
      <span class="k-chip">Estilo: ${proyecto.estilo_id || '—'}</span>
      <span class="k-chip">Motor: ${proyecto.motor || 'ollama'}</span>
    </div>
    ${badgeEnriquecimiento}
  `;
  
  // Botón nuevo proyecto
  const btnNuevoHTML = `
    <button id="btn-nuevo-proyecto" class="btn-sidebar">
      ✨ Nuevo proyecto
    </button>
  `;
  
  // Herramientas técnicas (colapsable)
  const herramientasHTML = `
    <details class="k-expander">
      <summary class="k-expander-header">
        <span class="k-expander-icon">▶</span>
        <span class="k-expander-title">🧠 Herramientas técnicas</span>
      </summary>
      <div class="k-expander-content">
        <p class="sidebar-caption">RAM de Ollama</p>
        <button id="btn-liberar-bge" class="btn-sidebar btn-secondary">
          Liberar RAM (descargar bge-m3)
        </button>
      </div>
    </details>
  `;
  
  // Métricas (colapsable)
  const metricasHTML = `
    <details class="k-expander">
      <summary class="k-expander-header">
        <span class="k-expander-icon">▶</span>
        <span class="k-expander-title">📊 Métricas</span>
      </summary>
      <div class="k-expander-content">
        <p class="sidebar-caption">Las métricas están disponibles en la página <b>📊 Métricas</b> del menú lateral.</p>
      </div>
    </details>
  `;
  
  // Nombre del proyecto (colapsable)
  const nombreProyectoHTML = `
    <details class="k-expander" open>
      <summary class="k-expander-header">
        <span class="k-expander-icon">▶</span>
        <span class="k-expander-title">📌 Nombre del proyecto</span>
      </summary>
      <div class="k-expander-content">
        <input 
          type="text" 
          id="input-nombre-proyecto" 
          class="input-sidebar" 
          value="${proyecto.nombre_proyecto || ''}"
          placeholder="Se llena automáticamente al completar el Paso 3…"
        />
      </div>
    </details>
  `;
  
  // Selector de sesiones (colapsable)
  let selectorHTML = `
    <details class="k-expander">
      <summary class="k-expander-header">
        <span class="k-expander-icon">▶</span>
        <span class="k-expander-title">Reanudar sesión</span>
      </summary>
      <div class="k-expander-content">
  `;
  
  try {
    const response = await fetch('/api/sessions/list');
    const data = await response.json();
    const sesiones = data.sesiones || [];
    
    // Excluir sesión actual
    const otras = sesiones.filter(s => s.session_id !== proyecto.session_id);
    
    if (otras.length === 0) {
      selectorHTML += '<p class="sidebar-caption">No hay otras sesiones guardadas todavía.</p>';
    } else {
      selectorHTML += '<select id="select-sesion" class="select-sidebar">';
      for (const s of otras) {
        const nombre = s.nombre_proyecto || 'Sin título';
        const paso = s.paso_actual || 'inicio';
        const modo = s.modo || '—';
        const label = `📌 ${nombre}  ·  ${modo}  ·  ${paso}`;
        selectorHTML += `<option value="${s.session_id}">${label}</option>`;
      }
      selectorHTML += '</select>';
      selectorHTML += `
        <button id="btn-cargar-sesion" class="btn-sidebar btn-secondary">
          📂 Cargar sesión
        </button>
      `;
    }
    
  } catch (err) {
    console.error('Error listando sesiones:', err);
    selectorHTML += '<p class="sidebar-caption error">Error cargando sesiones.</p>';
  }
  
  selectorHTML += '</div></details>';
  
  // Ensamblar sidebar
  sidebar.innerHTML = `
    ${headerHTML}
    <div class="sidebar-divider"></div>
    ${stepperHTML}
    <div class="sidebar-divider"></div>
    ${resumenHTML}
    <div class="sidebar-divider"></div>
    ${btnNuevoHTML}
    <div class="sidebar-divider"></div>
    ${herramientasHTML}
    <div class="sidebar-divider"></div>
    ${metricasHTML}
    <div class="sidebar-divider"></div>
    ${nombreProyectoHTML}
    <div class="sidebar-divider"></div>
    ${selectorHTML}
  `;
  
  // Event listeners
  const btnNuevo = document.getElementById('btn-nuevo-proyecto');
  if (btnNuevo) {
    btnNuevo.addEventListener('click', async () => {
      if (!confirm('¿Crear nuevo proyecto? Los cambios no guardados se perderán.')) return;
      
      const response = await createSession({
        modo: null,
        idioma: 'es-419',
        duracion_s: 72,
        duracion_modo: 'largo',
        num_partes: 1,
        paso_actual: 'inicio',
        pasos_completos: []
      });
      
      setSessionId(response.session_id);
      setProject(response.proyecto);
      
      // Recargar página
      window.location.reload();
    });
  }
  
  const btnCargar = document.getElementById('btn-cargar-sesion');
  if (btnCargar) {
    btnCargar.addEventListener('click', async () => {
      const select = document.getElementById('select-sesion');
      const sessionId = select.value;
      
      if (!sessionId) return;
      
      try {
        const response = await getSession(sessionId);
        setSessionId(sessionId);
        setProject(response.proyecto);
        
        // Recargar página
        window.location.reload();
        
      } catch (err) {
        console.error('Error cargando sesión:', err);
        alert('No se pudo cargar la sesión.');
      }
    });
  }
  
  // Handler para liberar RAM de Ollama
  const btnLiberarBge = document.getElementById('btn-liberar-bge');
  if (btnLiberarBge) {
    btnLiberarBge.addEventListener('click', async () => {
      try {
        // Llamar a endpoint de Ollama para descargar modelo bge-m3
        const response = await fetch('http://localhost:11434/api/generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: 'bge-m3:latest', keep_alive: 0 })
        });
        
        if (response.ok) {
          alert('bge-m3 descargado de RAM. Vuelve a generar las 3 versiones.');
        } else {
          throw new Error('Error en respuesta de Ollama');
        }
      } catch (err) {
        console.error('Error liberando RAM:', err);
        alert(`No se pudo descargar bge-m3: ${err.message}`);
      }
    });
  }
  
  // Handler para guardar nombre del proyecto
  const inputNombre = document.getElementById('input-nombre-proyecto');
  if (inputNombre) {
    inputNombre.addEventListener('blur', async () => {
      const nuevoNombre = inputNombre.value.trim();
      if (nuevoNombre !== proyecto.nombre_proyecto) {
        try {
          // Guardar en backend usando endpoint correcto
          await fetch('/api/session/update', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
              session_id: proyecto.session_id,
              updates: { nombre_proyecto: nuevoNombre }
            })
          });
          
          proyecto.nombre_proyecto = nuevoNombre;
          setProject(proyecto);
        } catch (err) {
          console.error('Error guardando nombre:', err);
        }
      }
    });
  }
}
