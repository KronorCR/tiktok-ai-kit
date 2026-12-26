/**
 * Paso 4: Personajes
 * Generar y editar fichas completas de personajes con LLM
 */

import { generarPersonajes } from '../api.js';
import { getState, setState } from '../state.js';
import { LoadingSpinner } from '../components/loading-spinner.js';
import { FichaPersonaje } from '../components/ficha-personaje.js';

class Paso4Personajes {
  constructor(container) {
    this.container = container;
    this.personajes = [];
    this.loadingSpinner = new LoadingSpinner();
  }

  /**
   * Renderizar paso completo
   */
  render() {
    // Cargar datos previos de sessionStorage
    const desglose = getState('desglose');
    const versionElegida = getState('version_elegida');
    const estilo = getState('estilo');
    
    if (!desglose || !versionElegida) {
      this.renderError('Faltan datos de pasos anteriores. Vuelve al Paso 3.');
      return;
    }

    // Verificar si ya existen personajes generados
    const personajesGuardados = getState('personajes_completos');
    if (personajesGuardados && personajesGuardados.length > 0) {
      this.personajes = personajesGuardados;
      this.renderPersonajes();
    } else {
      // Generar personajes por primera vez
      this.generarPersonajesInicial(desglose, versionElegida, estilo);
    }
  }

  /**
   * Generar personajes inicialmente con LLM
   */
  async generarPersonajesInicial(desglose, versionElegida, estilo) {
    this.container.innerHTML = '';
    this.container.appendChild(this.loadingSpinner.render(
      'Generando fichas completas de personajes...',
      'Esto puede tardar 20-30 segundos'
    ));

    try {
      this.loadingSpinner.start();
      
      const response = await generarPersonajes(desglose, versionElegida, estilo);
      
      this.loadingSpinner.stop();
      this.personajes = response.personajes || [];
      
      // Guardar en sessionStorage
      setState('personajes_completos', this.personajes);
      
      this.renderPersonajes();
      
    } catch (error) {
      console.error('Error generando personajes:', error);
      this.loadingSpinner.stop();
      this.renderError('No se pudieron generar los personajes. Intenta de nuevo.');
    }
  }

  /**
   * Renderizar lista de personajes
   */
  renderPersonajes() {
    this.container.innerHTML = `
      <div id="paso4" class="paso-container">
        <h2>🎭 Paso 4: Biblia de Personajes</h2>
        <p class="descripcion">
          Fichas completas para mantener coherencia visual en todas las escenas.
          Puedes editar cualquier campo haciendo clic sobre él.
        </p>

        <div class="personajes-stats">
          <div class="stat-item">
            <div class="stat-label">Total personajes</div>
            <div class="stat-value">${this.personajes.length}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Protagonistas</div>
            <div class="stat-value">${this.contarPorRol('protagonista')}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Antagonistas</div>
            <div class="stat-value">${this.contarPorRol('antagonista')}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Secundarios</div>
            <div class="stat-value">${this.contarPorRol('secundario')}</div>
          </div>
        </div>

        <div class="personajes-lista"></div>

        <div class="personajes-nota">
          <h4>💡 Nota de coherencia grupal</h4>
          <div class="nota-texto" 
               contenteditable="true" 
               data-placeholder="Describe cómo dialogan visualmente los personajes entre sí y con el estilo elegido">
            ${this.escapeHtml(getState('nota_coherencia_grupal') || '')}
          </div>
        </div>

        <div class="paso-navegacion">
          <button class="btn-paso btn-anterior">
            ⬅ Anterior
          </button>
          <button class="btn-paso btn-siguiente">
            Siguiente ➡
          </button>
        </div>
      </div>
    `;

    // Renderizar fichas de personajes
    const listaContainer = this.container.querySelector('.personajes-lista');
    this.personajes.forEach((personaje, indice) => {
      const ficha = new FichaPersonaje(
        personaje,
        indice,
        (idx, personajeActualizado) => this.onPersonajeChange(idx, personajeActualizado)
      );
      listaContainer.appendChild(ficha.render());
    });

    // Event listeners
    this.attachEventListeners();
  }

  /**
   * Manejar cambio en un personaje
   */
  onPersonajeChange(indice, personajeActualizado) {
    this.personajes[indice] = personajeActualizado;
    
    // Recalcular prompt_visual_final
    this.recalcularPromptVisual(indice);
    
    // Guardar en sessionStorage
    setState('personajes_completos', this.personajes);
  }

  /**
   * Recalcular prompt visual final de un personaje
   */
  recalcularPromptVisual(indice) {
    const personaje = this.personajes[indice];
    const estilo = getState('estilo');
    
    // Ensamblar: ancla + style_prompt del estilo
    const ancla = personaje.ancla_consistencia || '';
    const stylePrompt = estilo?.style_prompt || '';
    
    personaje.prompt_visual_final = `${ancla} ${stylePrompt}`.trim();
    
    // Actualizar en DOM
    const fichaElement = this.container.querySelector(`.ficha-personaje[data-indice="${indice}"]`);
    if (fichaElement) {
      const promptBox = fichaElement.querySelector('.prompt-box code');
      if (promptBox) {
        promptBox.textContent = personaje.prompt_visual_final;
      }
    }
  }

  /**
   * Adjuntar event listeners
   */
  attachEventListeners() {
    // Botones navegación
    const btnAnterior = this.container.querySelector('.btn-anterior');
    const btnSiguiente = this.container.querySelector('.btn-siguiente');
    
    btnAnterior.addEventListener('click', () => {
      window.mostrarPaso(3);
    });
    
    btnSiguiente.addEventListener('click', () => {
      this.guardarYContinuar();
    });

    // Nota de coherencia grupal
    const notaTexto = this.container.querySelector('.nota-texto');
    notaTexto.addEventListener('blur', () => {
      setState('nota_coherencia_grupal', notaTexto.textContent.trim());
    });
  }

  /**
   * Guardar cambios y avanzar
   */
  guardarYContinuar() {
    // Validar que todos los personajes tengan nombre
    const personajesSinNombre = this.personajes.filter(p => !p.nombre || p.nombre.trim() === '');
    if (personajesSinNombre.length > 0) {
      alert('Todos los personajes deben tener un nombre');
      return;
    }

    // Validar que anclas tengan al menos 35 palabras
    const personajesSinAncla = this.personajes.filter(p => {
      const palabras = (p.ancla_consistencia || '').trim().split(/\s+/).length;
      return palabras < 35;
    });
    if (personajesSinAncla.length > 0) {
      const confirmar = confirm(
        `${personajesSinAncla.length} personaje(s) tienen anclas con menos de 35 palabras. ¿Continuar de todos modos?`
      );
      if (!confirmar) return;
    }

    // Guardar en sessionStorage
    setState('personajes_completos', this.personajes);
    setState('personajes_editados', true);
    
    // Avanzar al Paso 5 (Escenarios)
    window.mostrarPaso(5);
  }

  /**
   * Contar personajes por rol
   */
  contarPorRol(rol) {
    return this.personajes.filter(p => p.rol === rol).length;
  }

  /**
   * Renderizar error
   */
  renderError(mensaje) {
    this.container.innerHTML = `
      <div id="paso4" class="paso-container">
        <h2>🎭 Paso 4: Personajes</h2>
        <div class="mensaje-error">
          <p>${mensaje}</p>
          <button class="btn-paso btn-anterior">⬅ Volver</button>
        </div>
      </div>
    `;

    this.container.querySelector('.btn-anterior').addEventListener('click', () => {
      window.mostrarPaso(3);
    });
  }

  /**
   * Escapar HTML
   */
  escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Autocargar cuando se incluye el módulo
document.addEventListener('DOMContentLoaded', () => {
  const paso4Container = document.getElementById('paso4-contenido');
  if (paso4Container && window.location.search.includes('paso=4')) {
    const paso4 = new Paso4Personajes(paso4Container);
    paso4.render();
  }
});

// Exportar para uso externo
window.Paso4Personajes = Paso4Personajes;

// Export ES6 para app.js
export { Paso4Personajes };
