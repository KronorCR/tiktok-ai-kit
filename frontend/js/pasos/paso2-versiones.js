/**
 * Paso 2: Elegir Versión/Historia
 * Replica src/ui/pasos_inicio.py::_render_paso_2_historia() EXACTO
 * Version: 2.0.4-nocache
 */

console.log('✅ paso2-versiones.js cargado - Version 2.0.4-nocache');

import { updateSession } from '../api.js';
import { getProject, setProject, getSessionId } from '../state.js';
import { crearBotonContinuar } from '../components/boton-continuar.js';
import { renderSeccionEnriquecimiento } from '../components/enriquecimiento-visual-v2.js';

export class Paso2Versiones {
  constructor(container) {
    this.container = container;
    this.sessionId = getSessionId();
    this.proyecto = getProject() || {};
  }

  async render() {
    this.container.innerHTML = '';

    // Caption con modo y estilo actual
    const estilo_nombre = (this.proyecto.estilo_data || {}).nombre || this.proyecto.estilo_id || '🎬';
    const modo_titulo = this._getModoTitulo(this.proyecto.modo);
    
    const caption = document.createElement('p');
    caption.className = 'intro-text';
    caption.innerHTML = `Modo: <strong>${modo_titulo}</strong> • Estilo visual: <strong>${estilo_nombre}</strong>`;
    this.container.appendChild(caption);

    // Tabs: Ollama (deshabilitado) y Gemini
    this._renderTabs();
    
    // Attachar event listeners después del render
    this._attachEventListeners();
  }

  _getModoTitulo(modo) {
    const MODOS_INFO = {
      'nueva_historia': 'Nueva historia',
      'remake': 'Remake',
      'segunda_parte': 'Segunda parte'
    };
    return MODOS_INFO[modo] || '—';
  }

  _renderTabs() {
    // Crear tabs (replica st.tabs)
    const tabsContainer = document.createElement('div');
    tabsContainer.className = 'tabs-container';
    
    const tabsHeader = document.createElement('div');
    tabsHeader.className = 'tabs-header';
    tabsHeader.innerHTML = `
      <button class="tab-btn" data-tab="ollama">🦙 Ollama (gratis)</button>
      <button class="tab-btn tab-btn--active" data-tab="gemini">✨ Gemini (preciso)</button>
    `;
    tabsContainer.appendChild(tabsHeader);
    
    const tabsContent = document.createElement('div');
    tabsContent.className = 'tabs-content';
    tabsContent.innerHTML = `
      <div class="tab-panel" data-tab="ollama" style="display: none;">
        ${this._renderTabOllama()}
      </div>
      <div class="tab-panel tab-panel--active" data-tab="gemini">
        ${this._renderTabGemini()}
      </div>
    `;
    tabsContainer.appendChild(tabsContent);
    
    this.container.appendChild(tabsContainer);
  }

  _attachEventListeners() {
    // Tabs
    this.container.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const tab = e.target.dataset.tab;
        this._switchTab(tab);
      });
    });
    
    // Slider de duración (solo Nueva Historia)
    const slider = this.container.querySelector('#gemini_duracion');
    const display = this.container.querySelector('#duracion_display');
    const sugerencia = this.container.querySelector('#partes_sugerencia');
    
    if (slider && display && sugerencia) {
      slider.addEventListener('input', (e) => {
        const val = parseInt(e.target.value);
        display.textContent = val;
        sugerencia.innerHTML = this._getPartesSugerencia(val);
      });
    }
    
    // Botón generar Nueva Historia
    const btnGenerar = this.container.querySelector('#btn_generar_gemini');
    if (btnGenerar) {
      btnGenerar.addEventListener('click', () => this._generarVersionesGemini());
    }
    
    // Botón extraer frames (Remake/Segunda)
    const btnExtraerFrames = this.container.querySelector('#btn_extraer_frames');
    if (btnExtraerFrames) {
      btnExtraerFrames.addEventListener('click', () => this._extraerFrames());
    }
    
    // Botón copiar prompt (Remake/Segunda)
    const btnCopiarPrompt = this.container.querySelector('#btn_copiar_prompt');
    if (btnCopiarPrompt) {
      btnCopiarPrompt.addEventListener('click', () => this._copiarPromptExtraccion());
    }
    
    // Botón generar remake (Remake/Segunda)
    const btnGenerarRemake = this.container.querySelector('#btn_generar_remake');
    if (btnGenerarRemake) {
      btnGenerarRemake.addEventListener('click', () => this._generarRemakeConGemini());
    }
  }

  _switchTab(tabName) {
    // Cambiar tab activo
    this.container.querySelectorAll('.tab-btn').forEach(btn => {
      btn.classList.toggle('tab-btn--active', btn.dataset.tab === tabName);
    });
    this.container.querySelectorAll('.tab-panel').forEach(panel => {
      panel.style.display = panel.dataset.tab === tabName ? 'block' : 'none';
      panel.classList.toggle('tab-panel--active', panel.dataset.tab === tabName);
    });
  }

  _renderTabOllama() {
    return `
      <div class="tab-disabled-message">
        <h3>🦙 Modo Ollama (gratis, local)</h3>
        <p class="caption">Esta opción está deshabilitada en producción. Solo se usa Gemini API para generación de historias.</p>
      </div>
    `;
  }

  _renderTabGemini() {
    const modo = this.proyecto.modo || '';
    
    if (modo === 'nueva_historia') {
      return this._renderGeminiNuevaHistoria();
    } else {
      return this._renderGeminiRemakeOSegunda();
    }
  }

  _renderGeminiNuevaHistoria() {
    const idea_actual = this.proyecto.idea_inicial || '';
    const duracion = this.proyecto.duracion_s || 72;
    
    return `
      <div class="gemini-nueva-historia">
        <h3>✨ Modo Gemini (preciso) · Nueva historia</h3>
        <p class="caption">No necesitas un video. Escribe tu idea y Gemini genera los personajes, el arco y los beats de tu historia original.</p>
        
        <div class="form-group">
          <label>Tu idea o premisa</label>
          <textarea id="gemini_tesis" rows="4" class="form-textarea" placeholder="Ej. Una zanahoria descubre que su vecino es espía...">${idea_actual}</textarea>
        </div>
        
        <div class="form-group">
          <label>Duración objetivo (s): <span id="duracion_display">${duracion}</span></label>
          <input type="range" id="gemini_duracion" class="form-slider" min="40" max="120" step="6" value="${duracion}">
          <p class="caption" id="partes_sugerencia">${this._getPartesSugerencia(duracion)}</p>
        </div>
        
        <button id="btn_generar_gemini" class="btn-primary">🚀 Generar 3 versiones con Gemini</button>
        
        <div id="versiones_container" style="display: none; margin-top: 2rem;">
          <!-- Versiones se cargarán aquí -->
        </div>
      </div>
    `;
  }

  _renderGeminiRemakeOSegunda() {
    const video_nombre = this.proyecto.video_referencia ? 
      this.proyecto.video_referencia.split('/').pop().split('\\').pop() : 
      'Sin video seleccionado';
    
    return `
      <div class="gemini-remake">
        <h3>✨ Modo Gemini · ${this._getModoTitulo(this.proyecto.modo)}</h3>
        <p class="caption">
          Revisa los micro-fotogramas del video, copia el prompt de extracción, ejecútalo en Gemini 
          adjuntando el video y pega el JSON resultante (editable antes de continuar).
        </p>
        
        <div class="video-info">
          <h4>Video seleccionado</h4>
          <p><strong>${video_nombre}</strong></p>
        </div>
        
        <div class="frames-section">
          <h4>1. Grilla de micro-fotogramas del video</h4>
          <button id="btn_extraer_frames" class="btn-secondary">🎞️ Extraer frames (cada 1-2s)</button>
          <div id="frames_grid" class="frames-grid"></div>
        </div>
        
        <div class="prompt-section">
          <h4>2. Prompt de extracción para Gemini</h4>
          <div class="prompt-actions">
            <button id="btn_copiar_prompt" class="btn-secondary">📋 Copiar prompt</button>
            <p class="caption">Copia el prompt, adjunta el video en Gemini Pro/Thinking y pega el JSON abajo.</p>
          </div>
          <details class="prompt-details">
            <summary>Ver prompt completo de extracción (SPEC)</summary>
            <textarea readonly class="prompt-spec" rows="10" id="prompt_spec_text"><!-- Se carga desde backend --></textarea>
          </details>
        </div>
        
        <div class="json-section">
          <h4>3. Pega y revisa la ficha JSON de Gemini</h4>
          <textarea id="gemini_ficha_json" class="form-textarea" rows="12" 
            placeholder='{\n  "idioma": "es-419",\n  "duracion_s": 60,\n  "total_planos": 8,\n  ...\n}'>${this._getFichaJsonInicial()}</textarea>
          <button id="btn_generar_remake" class="btn-primary">✨ Generar 3 versiones con Gemini</button>
        </div>
        
        <div id="versiones_remake_container" style="display: none; margin-top: 2rem;">
          <!-- Versiones se cargarán aquí -->
        </div>
      </div>
    `;
  }

  _getFichaJsonInicial() {
    if (this.proyecto.ficha_maestra && this.proyecto.motor === 'gemini') {
      return JSON.stringify(this.proyecto.ficha_maestra, null, 2);
    }
    return '';
  }

  _getPartesSugerencia(duracion_s) {
    const umbral = 72 * 1.15; // 82.8
    const partes = duracion_s <= umbral ? 1 : 2;
    return `💡 Con ${duracion_s}s, recomendamos <strong>${partes} parte${partes > 1 ? 's' : ''}</strong>`;
  }

  async _generarVersionesGemini() {
    const tesis = this.container.querySelector('#gemini_tesis')?.value?.trim();
    const duracion = parseInt(this.container.querySelector('#gemini_duracion')?.value || 72);
    
    if (!tesis) {
      alert('⚠️ Escribe una idea antes de generar');
      return;
    }
    
    console.log('TODO: Generar 3 versiones con Gemini', { tesis, duracion });
    // TODO: Llamar endpoint /api/historia/generar-versiones
    alert('🚧 Función en construcción: Generar 3 versiones con Gemini');
  }
  
  async _extraerFrames() {
    if (!this.proyecto.video_referencia) {
      alert('⚠️ No hay video seleccionado en Paso 0');
      return;
    }
    
    const btnExtraer = this.container.querySelector('#btn_extraer_frames');
    const framesGrid = this.container.querySelector('#frames_grid');
    
    btnExtraer.disabled = true;
    btnExtraer.setAttribute('aria-busy', 'true'); // Accesibilidad
    btnExtraer.innerHTML = `
      <span class="spinner"></span>
      Extrayendo frames...
    `;
    
    // Skeleton screen para preservar layout (UX guideline: HIGH severity)
    framesGrid.innerHTML = `
      <div class="frames-loading" role="status" aria-live="polite">
        <div class="spinner-large"></div>
        <p>Extrayendo frames del video con ffmpeg...</p>
        <p class="caption">Esto puede tomar 10-20 segundos</p>
      </div>
    `;
    framesGrid.style.display = 'block';
    
    try {
      const response = await fetch(`/api/historia/extraer-frames?video_path=${encodeURIComponent(this.proyecto.video_referencia)}`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${await response.text()}`);
      }
      
      const data = await response.json();
      this._renderFramesGrid(data.frames);
      
      // Guardar frames en proyecto para componente de enriquecimiento
      this.proyecto.frames = data.frames;
      setProject(this.proyecto);
      await updateSession(this.sessionId, { frames: data.frames });
      
      btnExtraer.innerHTML = '✅ Frames extraídos';
      btnExtraer.disabled = false;
      btnExtraer.removeAttribute('aria-busy');
    } catch (error) {
      console.error('Error extrayendo frames:', error);
      alert(`❌ Error: ${error.message}`);
      btnExtraer.disabled = false;
      btnExtraer.removeAttribute('aria-busy');
      btnExtraer.innerHTML = '🎞️ Extraer frames (cada 1-2s)';
      framesGrid.style.display = 'none';
    }
  }
  
  _renderFramesGrid(frames) {
    const grid = this.container.querySelector('#frames_grid');
    if (!grid || !frames || frames.length === 0) return;
    
    grid.innerHTML = frames.map(frame => `
      <div class="frame-item">
        <img src="${frame.url}" alt="Frame ${frame.index}" loading="lazy">
        <p class="frame-caption">#${String(frame.index).padStart(2, '0')} → ${frame.timestamp_fmt}</p>
      </div>
    `).join('');
    
    grid.style.display = 'grid';
  }
  
  async _copiarPromptExtraccion() {
    try {
      const response = await fetch('/api/historia/prompt-extraccion-gemini');
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const data = await response.json();
      await navigator.clipboard.writeText(data.prompt);
      
      // Mostrar prompt en el textarea
      const promptSpec = this.container.querySelector('#prompt_spec_text');
      if (promptSpec) {
        promptSpec.value = data.prompt;
      }
      
      // Feedback visual
      const btn = this.container.querySelector('#btn_copiar_prompt');
      const textoOriginal = btn.textContent;
      btn.textContent = '✅ Prompt copiado';
      setTimeout(() => {
        btn.textContent = textoOriginal;
      }, 2000);
    } catch (error) {
      console.error('Error copiando prompt:', error);
      alert(`❌ Error: ${error.message}`);
    }
  }
  
  async _generarRemakeConGemini() {
    const fichaJson = this.container.querySelector('#gemini_ficha_json')?.value?.trim();
    
    if (!fichaJson) {
      alert('⚠️ Pega el JSON de respuesta de Gemini antes de continuar');
      return;
    }
    
    // Validar JSON
    let ficha;
    try {
      ficha = JSON.parse(fichaJson);
    } catch (e) {
      alert(`❌ JSON inválido: ${e.message}`);
      return;
    }
    
    const btnGenerar = this.container.querySelector('#btn_generar_remake');
    const versionesContainer = this.container.querySelector('#versiones_remake_container');
    
    btnGenerar.disabled = true;
    btnGenerar.setAttribute('aria-busy', 'true'); // Accesibilidad
    btnGenerar.innerHTML = `
      <span class="spinner"></span>
      Generando 3 versiones...
    `;
    
    // Skeleton screen con role y aria-live (UX guideline: HIGH severity)
    versionesContainer.innerHTML = `
      <div class="versiones-loading" role="status" aria-live="polite">
        <div class="spinner-large"></div>
        <h3>Generando 3 versiones con LLM...</h3>
        <p class="caption">Groq → Gemini → Ollama (orquestador inteligente)</p>
        <p class="caption">Esto puede tomar 20-40 segundos</p>
      </div>
    `;
    versionesContainer.style.display = 'block';
    
    try {
      const response = await fetch('/api/historia/generar-versiones-remake', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: this.sessionId,
          ficha_maestra: ficha,
          estilo_data: this.proyecto.estilo_data,
          excluded_angles: this.proyecto.excluded_angles || [],
          modo: this.proyecto.modo
        })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${await response.text()}`);
      }
      
      const data = await response.json();
      
      // Actualizar proyecto con versiones generadas
      this.proyecto.motor = 'gemini';
      this.proyecto.ficha_maestra = ficha;
      this.proyecto.versiones_generadas = data.versiones;
      setProject(this.proyecto);
      
      await updateSession(this.sessionId, this.proyecto);
      
      // Renderizar grid de versiones
      this._renderGridVersiones(data.versiones);
      
      btnGenerar.innerHTML = '✅ Generado';
      btnGenerar.disabled = false;
      btnGenerar.removeAttribute('aria-busy');
    } catch (error) {
      console.error('Error generando versiones:', error);
      alert(`❌ Error: ${error.message}`);
      btnGenerar.disabled = false;
      btnGenerar.removeAttribute('aria-busy');
      btnGenerar.innerHTML = '✨ Generar 3 versiones con Gemini';
      versionesContainer.style.display = 'none';
    }
  }
  
  _renderGridVersiones(versiones) {
    const container = this.container.querySelector('#versiones_remake_container');
    if (!container) return;
    
    container.innerHTML = `
      <h3>✅ 3 versiones generadas</h3>
      <p class="caption">Revisa cada versión y selecciona la que más te guste</p>
      <div class="versiones-grid">
        ${versiones.map((v, idx) => this._renderTarjetaVersion(v, idx)).join('')}
      </div>
      <div style="margin-top: 2rem; text-align: center;">
        <button id="btn_elegir_version" class="btn-primary" disabled>
          ✓ Elegir versión seleccionada
        </button>
      </div>
    `;
    
    container.style.display = 'block';
    
    // Attachar eventos de selección
    container.querySelectorAll('.tarjeta-version').forEach((card, idx) => {
      card.addEventListener('click', () => this._seleccionarVersion(idx));
    });
    
    const btnElegir = container.querySelector('#btn_elegir_version');
    btnElegir.addEventListener('click', () => this._confirmarVersionElegida());
  }
  
  _renderTarjetaVersion(version, index) {
    // version YA viene normalizada desde src/pipeline_utils.py::_normalizar_version_dict
    // Schema: VersionHistoria de schemas_v2.py
    // Campos: id, angulo, titulo, tesis_central, sinopsis, personajes, gancho_final, etc.
    
    return `
      <div class="tarjeta-version" data-index="${index}">
        <div class="tarjeta-version-header">
          <div class="tarjeta-version-numero">${version.id}</div>
          <div class="tarjeta-version-check">✓</div>
        </div>
        <div class="tarjeta-version-angulo">${version.angulo}</div>
        <h4 class="tarjeta-version-titulo">${version.titulo}</h4>
        <div class="tarjeta-version-seccion">
          <div class="tarjeta-version-label">Tesis Central</div>
          <div class="tarjeta-version-contenido">${version.tesis_central}</div>
        </div>
        <div class="tarjeta-version-seccion">
          <div class="tarjeta-version-label">Sinopsis</div>
          <div class="tarjeta-version-contenido">${version.sinopsis}</div>
        </div>
        <div class="tarjeta-version-seccion">
          <div class="tarjeta-version-label">Gancho Final</div>
          <div class="tarjeta-version-contenido">${version.gancho_final}</div>
        </div>
        ${version.personajes && version.personajes.length > 0 ? `
        <div class="tarjeta-version-seccion">
          <div class="tarjeta-version-label">Personajes (${version.personajes.length})</div>
          <div class="tarjeta-version-beats">
            ${version.personajes.slice(0, 3).map((p, i) => `
              <div class="tarjeta-version-beat">
                <div class="tarjeta-version-beat-numero">${i + 1}</div>
                <div class="tarjeta-version-beat-texto">${p.nombre} (${p.rol})</div>
              </div>
            `).join('')}
            ${version.personajes.length > 3 ? `<p class="caption">+ ${version.personajes.length - 3} personajes más...</p>` : ''}
          </div>
        </div>
        ` : ''}
      </div>
    `;
  }
  
  _seleccionarVersion(index) {
    // Remover selección previa
    this.container.querySelectorAll('.tarjeta-version').forEach(card => {
      card.classList.remove('seleccionada');
    });
    
    // Seleccionar nueva con feedback visual
    const card = this.container.querySelector(`.tarjeta-version[data-index="${index}"]`);
    card.classList.add('seleccionada');
    
    // Scroll suave a la tarjeta seleccionada
    card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    
    // Habilitar botón elegir con animación
    const btnElegir = this.container.querySelector('#btn_elegir_version');
    btnElegir.disabled = false;
    btnElegir.style.animation = 'pulse 0.5s ease';
    
    this.versionSeleccionadaIdx = index;
  }
  
  async _confirmarVersionElegida() {
    if (this.versionSeleccionadaIdx === undefined) return;
    
    const versionElegida = this.proyecto.versiones_generadas[this.versionSeleccionadaIdx];
    
    // Feedback visual antes de guardar
    const btnElegir = this.container.querySelector('#btn_elegir_version');
    btnElegir.disabled = true;
    btnElegir.innerHTML = `
      <span class="spinner"></span>
      Guardando selección...
    `;
    
    this.proyecto.version_elegida = versionElegida;
    this.proyecto.tesis_editada = versionElegida.tesis_central;
    
    setProject(this.proyecto);
    await updateSession(this.sessionId, this.proyecto);
    
    // Feedback de éxito
    btnElegir.innerHTML = '✅ Guardado';
    
    // Renderizar botón Continuar después de guardar
    setTimeout(() => {
      this._renderSeccionEnriquecimientoVisual();
      this._renderBotonContinuar();
    }, 500);
  }
  /**
   * Renderizar sección de enriquecimiento visual
   * Solo si hay ficha_maestra (modo Remake/Segunda)
   */
  _renderSeccionEnriquecimientoVisual() {
    console.log('🚨 [DEBUG] _renderSeccionEnriquecimientoVisual() LLAMADO');
    
    if (!this.proyecto.ficha_maestra) {
      console.log('No hay ficha_maestra, omitiendo enriquecimiento visual');
      return;
    }

    const container = this.container.querySelector('#versiones_remake_container');
    if (!container) {
      console.log('❌ Container #versiones_remake_container no encontrado');
      return;
    }

    // Verificar si ya existe la sección (evitar duplicados)
    if (container.querySelector('#enriquecimiento-visual-section')) {
      console.log('Sección de enriquecimiento ya existe, omitiendo');
      return;
    }

    // Crear contenedor para enriquecimiento
    const enriquecimientoContainer = document.createElement('div');
    enriquecimientoContainer.id = 'enriquecimiento-visual-section';
    enriquecimientoContainer.style.marginTop = '2rem';

    // Renderizar componente de enriquecimiento
    renderSeccionEnriquecimiento(enriquecimientoContainer);

    // Insertar antes del botón Continuar (si existe) o al final
    const btnContinuar = container.querySelector('.continuar-section');
    if (btnContinuar) {
      container.insertBefore(enriquecimientoContainer, btnContinuar);
    } else {
      container.appendChild(enriquecimientoContainer);
    }
    
    console.log('✅ Sección de enriquecimiento visual renderizada');
  }


  /**
   * Renderizar botón Continuar al Paso 3
   */
  _renderBotonContinuar() {
    // Remover botón anterior si existe
    const btnAnterior = this.container.querySelector('.continuar-section');
    if (btnAnterior) btnAnterior.remove();

    // Buscar contenedor de versiones
    const container = this.container.querySelector('#versiones_remake_container');
    if (!container) return;

    // Crear divider
    const divider = document.createElement('hr');
    divider.className = 'divider';
    container.appendChild(divider);

    // Crear botón Continuar con validación
    const botonContinuar = crearBotonContinuar({
      pasoActualId: 'historia',
      pasoSiguienteNum: 3,
      pasoSiguienteNombre: 'Desglose',
      onContinuar: async () => {
        // Guardar paso_actual antes de navegar
        this.proyecto.paso_actual = 'desglose';
        await updateSession(this.sessionId, { paso_actual: 'desglose' });
        setProject(this.proyecto);
      }
    });

    container.appendChild(botonContinuar);
  }
}
