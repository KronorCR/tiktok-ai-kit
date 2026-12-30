/**
 * Paso 3: Desglose escena por escena
 * Replica src/ui/pasos_produccion.py::_render_paso_3_desglose()
 */

import { updateSession } from '../api.js';
import { getProject, setProject, getSessionId } from '../state.js';
import { crearBotonContinuar } from '../components/boton-continuar.js';

export class Paso3Desglose {
  constructor(container) {
    this.container = container;
    this.sessionId = getSessionId();
    this.proyecto = getProject() || {};
    this.breakdown = null;
    this.isGenerating = false;
  }

  async render() {
    // 🔍 DEBUG: Log para detectar llamadas duplicadas
    console.log('[Paso3-DEBUG] render() llamado', {
      timestamp: new Date().toISOString(),
      hasBreakdown: !!this.proyecto.breakdown,
      containerChildren: this.container.children.length,
      stackTrace: new Error().stack.slice(0, 500)
    });
    
    this.container.innerHTML = '';
    
    // Verificar que haya versión elegida
    if (!this.proyecto.version_elegida) {
      const error = document.createElement('div');
      error.className = 'mensaje-advertencia';
      error.textContent = '⚠️ Debes elegir una versión de historia en el Paso 2 primero';
      this.container.appendChild(error);
      
      const btnVolver = document.createElement('button');
      btnVolver.className = 'btn-secondary';
      btnVolver.textContent = '⬅ Volver al Paso 2';
      btnVolver.addEventListener('click', () => window.mostrarPaso(2));
      this.container.appendChild(btnVolver);
      return;
    }
    
    // Header con caption y botón regenerar
    this._renderHeader();
    
    // Cargar breakdown existente o generar nuevo
    this.breakdown = this.proyecto.breakdown;
    
    if (!this.breakdown && !this.isGenerating) {
      await this._generarDesglose();
      // ✅ FIX B: _generarDesglose() ya llama render() después de generar
      // No necesitamos continuar renderizando aquí (causa duplicación)
      return;
    }
    
    if (this.breakdown) {
      this._renderBreakdown();
    }
  }

  /**
   * Header con caption y botón regenerar
   */
  _renderHeader() {
    const header = document.createElement('div');
    header.className = 'desglose-header';
    
    const caption = document.createElement('p');
    caption.className = 'intro-text';
    caption.textContent = 'Personajes, selector de hook de Escena 1 y guion escena por escena.';
    header.appendChild(caption);
    
    // Solo mostrar botón regenerar si ya hay breakdown
    if (this.proyecto.breakdown) {
      const btnRegenerar = document.createElement('button');
      btnRegenerar.className = 'btn-secondary btn-regenerar';
      btnRegenerar.id = 'btn-regenerar-desglose';
      btnRegenerar.innerHTML = '<span class="btn-text">🔄 Regenerar</span>';
      btnRegenerar.addEventListener('click', async () => {
        // Mostrar loading en el botón
        btnRegenerar.disabled = true;
        btnRegenerar.setAttribute('aria-busy', 'true');
        btnRegenerar.innerHTML = '<span class="spinner-inline"></span><span class="btn-text">Regenerando...</span>';
        
        this.breakdown = null;
        this.proyecto.breakdown = null;
        await this._generarDesglose();
        
        // Restaurar botón (si aún existe en DOM)
        if (document.getElementById('btn-regenerar-desglose')) {
          btnRegenerar.disabled = false;
          btnRegenerar.removeAttribute('aria-busy');
          btnRegenerar.innerHTML = '<span class="btn-text">🔄 Regenerar</span>';
        }
      });
      header.appendChild(btnRegenerar);
    }
    
    this.container.appendChild(header);
  }

  /**
   * Generar desglose con LLM
   */
  async _generarDesglose() {
    if (this.isGenerating) return;
    
    this.isGenerating = true;
    
    try {
      // Mostrar loading
      const loading = document.createElement('div');
      loading.className = 'loading-desglose';
      loading.setAttribute('role', 'status');
      loading.setAttribute('aria-live', 'polite');
      loading.innerHTML = `
        <div class="loading-content">
          <div class="spinner"></div>
          <p>⏳ Generando desglose escena por escena con IA...</p>
          <p class="loading-caption">Esto puede tomar 30-60 segundos</p>
        </div>
      `;
      this.container.appendChild(loading);
      
      // Llamar endpoint
      const response = await fetch('/api/historia/generar-desglose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proyecto: this.proyecto })
      });
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }
      
      const data = await response.json();
      this.breakdown = data.breakdown;
      
      // Guardar en proyecto y sesión
      this.proyecto.breakdown = this.breakdown;
      await updateSession(this.sessionId, { 
        breakdown: this.breakdown,
        pasos_completos: [...new Set([...(this.proyecto.pasos_completos || []), 'desglose'])],
        paso_actual: 'personajes'
      });
      setProject(this.proyecto);
      
      // Remover loading y renderizar
      loading.remove();
      this.render();
      
    } catch (err) {
      console.error('Error generando desglose:', err);
      
      // Remover loading y mostrar error
      const loading = this.container.querySelector('.loading-desglose');
      if (loading) loading.remove();
      
      const errorDiv = document.createElement('div');
      errorDiv.className = 'error-desglose';
      errorDiv.innerHTML = `
        <p class="form-error">❌ No se pudo generar el desglose: ${err.message}</p>
        <button class="btn-primary btn-reintentar">🔄 Reintentar generación</button>
      `;
      
      const btnReintentar = errorDiv.querySelector('.btn-reintentar');
      btnReintentar.addEventListener('click', async () => {
        errorDiv.remove();
        await this._generarDesglose();
      });
      
      this.container.appendChild(errorDiv);
      
    } finally {
      this.isGenerating = false;
    }
  }

  /**
   * Renderizar breakdown completo
   */
  _renderBreakdown() {
    // Sugerencia de duración (si existe)
    this._renderSugerenciaDuracion();
    
    // Bloque 1: Personajes
    this._renderPersonajes();
    
    // Bloque 2: Selector de Hook
    this._renderSelectorHook();
    
    // Bloque 3: Escenas
    this._renderEscenas();
    
    // Botón continuar
    this._renderContinuar();
  }

  /**
   * Sugerencia de ajuste de duración
   */
  _renderSugerenciaDuracion() {
    const duracionObjetivo = parseInt(this.proyecto.duracion_s || 60);
    const duracionSugerida = this.breakdown.duracion_sugerida_s;
    const resuelto = this.breakdown._duracion_sugerida_resuelta;
    
    if (!duracionSugerida || resuelto) {
      // Mostrar caption de duración actual
      const totalReal = this.breakdown.scenes.reduce((sum, s) => sum + parseInt(s.duration_sec || 0), 0);
      const caption = document.createElement('p');
      caption.className = 'caption';
      caption.innerHTML = `⏱️ Duración evaluada: <strong>${duracionObjetivo}s</strong> objetivo · suma real del desglose: <strong>${totalReal}s</strong> (ritmo adecuado).`;
      this.container.appendChild(caption);
      return;
    }
    
    // Mostrar sugerencia de ajuste
    const motivo = this.breakdown.duracion_motivo || 'diálogos y pausas más naturales';
    
    const sugerencia = document.createElement('div');
    sugerencia.className = 'sugerencia-duracion';
    sugerencia.innerHTML = `
      <p class="sugerencia-texto">
        ⏱️ <strong>Ajuste de duración sugerido:</strong> Tu objetivo actual es <strong>${duracionObjetivo}s</strong>, 
        pero al armar los diálogos reales la IA recomienda <strong>${duracionSugerida}s</strong> (${motivo}).
      </p>
      <div class="sugerencia-botones">
        <button class="btn-primary btn-aceptar-duracion">✅ Usar ${duracionSugerida}s y reajustar desglose</button>
        <button class="btn-secondary btn-mantener-duracion">Mantener ${duracionObjetivo}s</button>
      </div>
    `;
    
    const btnAceptar = sugerencia.querySelector('.btn-aceptar-duracion');
    btnAceptar.addEventListener('click', async () => {
      this.proyecto.duracion_s = duracionSugerida;
      this.proyecto.breakdown = null;
      await updateSession(this.sessionId, { duracion_s: duracionSugerida, breakdown: null });
      setProject(this.proyecto);
      this.render();
    });
    
    const btnMantener = sugerencia.querySelector('.btn-mantener-duracion');
    btnMantener.addEventListener('click', async () => {
      this.breakdown._duracion_sugerida_resuelta = true;
      this.proyecto.breakdown = this.breakdown;
      await updateSession(this.sessionId, { breakdown: this.breakdown });
      setProject(this.proyecto);
      this.render();
    });
    
    this.container.appendChild(sugerencia);
  }

  /**
   * Bloque 1: Personajes
   */
  _renderPersonajes() {
    // 🔍 DEBUG: Detectar llamadas duplicadas
    console.log('[Paso3-DEBUG] _renderPersonajes() llamado', {
      numPersonajes: this.breakdown.characters?.length,
      containerChildren: this.container.children.length
    });
    
    const section = document.createElement('div');
    section.className = 'personajes-section';
    
    const titulo = document.createElement('h3');
    titulo.textContent = '1. Tus personajes';
    section.appendChild(titulo);
    
    const characters = this.breakdown.characters || [];
    
    if (characters.length === 0) {
      const mensaje = document.createElement('p');
      mensaje.className = 'caption';
      mensaje.textContent = 'No se generaron personajes en este desglose.';
      section.appendChild(mensaje);
      this.container.appendChild(section);
      return;
    }
    
    // Grid de personajes (4 por fila)
    for (let i = 0; i < characters.length; i += 4) {
      const fila = characters.slice(i, i + 4);
      const grid = document.createElement('div');
      grid.className = 'personajes-grid';
      grid.style.gridTemplateColumns = `repeat(${fila.length}, 1fr)`;
      
      for (const char of fila) {
        const card = this._crearTarjetaPersonaje(char);
        grid.appendChild(card);
      }
      
      section.appendChild(grid);
    }
    
    // Info sobre edición
    const info = document.createElement('div');
    info.className = 'info-personajes';
    info.textContent = '💡 ¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al final.';
    section.appendChild(info);
    
    this.container.appendChild(section);
  }

  /**
   * Crear tarjeta de personaje individual
   */
  _crearTarjetaPersonaje(char) {
    const card = document.createElement('div');
    card.className = 'personaje-card';
    
    const nombre = document.createElement('h4');
    nombre.textContent = char.nombre || 'Personaje';
    card.appendChild(nombre);
    
    // Chip de rasgo
    if (char.rasgo) {
      const chip = document.createElement('span');
      chip.className = 'k-chip chip-rasgo';
      chip.textContent = char.rasgo;
      card.appendChild(chip);
    }
    
    // Metadatos
    const meta = document.createElement('p');
    meta.className = 'personaje-meta';
    meta.innerHTML = `
      <strong>ID:</strong> <code>${char.id || '—'}</code><br>
      <strong>Rol:</strong> ${char.rol || '—'}<br>
      <strong>Edad:</strong> ${char.edad_aparente || '—'}
    `;
    card.appendChild(meta);
    
    return card;
  }

  /**
   * Bloque 2: Selector de Hook (Escena 1)
   */
  _renderSelectorHook() {
    const section = document.createElement('div');
    section.className = 'hooks-section';
    
    const titulo = document.createElement('h3');
    titulo.textContent = '2. Selector de HOOK (Escena 1)';
    section.appendChild(titulo);
    
    const hooks = this.breakdown.hooks || [];
    const selectedHookId = this.breakdown.selected_hook_id;
    
    if (hooks.length === 0) {
      const mensaje = document.createElement('p');
      mensaje.className = 'caption';
      mensaje.textContent = 'No se generaron hooks alternativos.';
      section.appendChild(mensaje);
      this.container.appendChild(section);
      return;
    }
    
    // Grid de hooks
    const grid = document.createElement('div');
    grid.className = 'hooks-grid';
    grid.style.gridTemplateColumns = `repeat(${hooks.length}, 1fr)`;
    
    for (const hook of hooks) {
      const card = this._crearTarjetaHook(hook, selectedHookId);
      grid.appendChild(card);
    }
    
    section.appendChild(grid);
    this.container.appendChild(section);
  }

  /**
   * Crear tarjeta de hook individual
   */
  _crearTarjetaHook(hook, selectedHookId) {
    const esElegido = hook.id === selectedHookId;
    
    const card = document.createElement('div');
    card.className = `hook-card ${esElegido ? 'hook-card--elegido' : ''}`;
    
    const categoria = document.createElement('div');
    categoria.className = 'hook-categoria';
    categoria.textContent = `${hook.categoria || 'Hook'} ${esElegido ? '✅' : ''}`;
    card.appendChild(categoria);
    
    const preview = document.createElement('div');
    preview.className = 'hook-preview';
    preview.textContent = hook.texto_preview || '';
    card.appendChild(preview);
    
    const btn = document.createElement('button');
    btn.className = `btn-elegir-hook ${esElegido ? 'btn-primary' : 'btn-secondary'}`;
    btn.textContent = esElegido ? '✅ Elegido' : 'Elegir';
    btn.addEventListener('click', async () => {
      await this._seleccionarHook(hook);
    });
    card.appendChild(btn);
    
    return card;
  }

  /**
   * Seleccionar hook y actualizar Escena 1
   */
  async _seleccionarHook(hook) {
    try {
      // Actualizar breakdown
      this.breakdown.selected_hook_id = hook.id;
      
      // Actualizar diálogo de Escena 1 con el hook elegido
      const escena1 = this.breakdown.scenes[0];
      if (escena1) {
        escena1.dialogo = hook.dialogo || escena1.dialogo;
      }
      
      // Guardar en proyecto
      this.proyecto.breakdown = this.breakdown;
      await updateSession(this.sessionId, { breakdown: this.breakdown });
      setProject(this.proyecto);
      
      // Re-renderizar
      this.render();
      
      // Mostrar mensaje de éxito
      const mensaje = document.createElement('div');
      mensaje.className = 'mensaje-exito';
      mensaje.textContent = 'Se actualizó el diálogo de la Escena 1.';
      this.container.insertBefore(mensaje, this.container.firstChild);
      
      // Remover mensaje después de 3s
      setTimeout(() => mensaje.remove(), 3000);
      
    } catch (err) {
      console.error('Error seleccionando hook:', err);
      alert(`Error al guardar: ${err.message}`);
    }
  }

  /**
   * Bloque 3: Escenas
   */
  _renderEscenas() {
    const section = document.createElement('div');
    section.className = 'escenas-section';
    
    const titulo = document.createElement('h3');
    titulo.textContent = '3. Escenas';
    section.appendChild(titulo);
    
    const scenes = this.breakdown.scenes || [];
    
    if (scenes.length === 0) {
      const mensaje = document.createElement('p');
      mensaje.className = 'caption';
      mensaje.textContent = 'No se generaron escenas en este desglose.';
      section.appendChild(mensaje);
      this.container.appendChild(section);
      return;
    }
    
    // Renderizar cada escena
    for (const scene of scenes) {
      const card = this._crearTarjetaEscena(scene);
      section.appendChild(card);
    }
    
    this.container.appendChild(section);
  }

  /**
   * Crear tarjeta de escena individual
   */
  _crearTarjetaEscena(scene) {
    const card = document.createElement('div');
    card.className = 'escena-card';
    
    // Header
    const header = document.createElement('div');
    header.className = 'escena-header';
    header.innerHTML = `
      <h4>Escena ${scene.id || '?'}</h4>
      <span class="escena-duracion">${scene.duration_sec || 0}s</span>
    `;
    card.appendChild(header);
    
    // Título
    const titulo = document.createElement('div');
    titulo.className = 'escena-titulo';
    titulo.textContent = scene.titulo || '—';
    card.appendChild(titulo);
    
    // Descripción (action)
    const descripcion = document.createElement('div');
    descripcion.className = 'escena-descripcion';
    descripcion.textContent = scene.action || '—';
    card.appendChild(descripcion);
    
    // Diálogos (array de {character_id, text})
    if (scene.dialogues && scene.dialogues.length > 0) {
      const dialogoSection = document.createElement('div');
      dialogoSection.className = 'escena-dialogo';
      
      const dialogoLabel = document.createElement('strong');
      dialogoLabel.textContent = 'Diálogos:';
      dialogoSection.appendChild(dialogoLabel);
      
      for (const dlg of scene.dialogues) {
        if (dlg.text && dlg.text.trim()) {
          const dialogoItem = document.createElement('p');
          dialogoItem.innerHTML = `<em>${dlg.character_id}:</em> ${dlg.text}`;
          dialogoSection.appendChild(dialogoItem);
        }
      }
      
      card.appendChild(dialogoSection);
    }
    
    // Metadatos
    const meta = document.createElement('div');
    meta.className = 'escena-meta';
    
    // Personajes presentes
    if (scene.characters_present && scene.characters_present.length > 0) {
      const personajes = document.createElement('div');
      personajes.innerHTML = `<strong>Personajes:</strong> ${scene.characters_present.join(', ')}`;
      meta.appendChild(personajes);
    }
    
    // Escenario y encuadre
    const escenarioEncuadre = document.createElement('div');
    escenarioEncuadre.innerHTML = `<strong>Escenario:</strong> ${scene.escenario || '—'} · <strong>Encuadre:</strong> ${scene.encuadre || '—'}`;
    meta.appendChild(escenarioEncuadre);
    
    card.appendChild(meta);
    
    return card;
  }

  /**
   * Botón continuar al Paso 4
   */
  _renderContinuar() {
    if (!this.breakdown) return;
    
    const divider = document.createElement('hr');
    divider.className = 'divider';
    this.container.appendChild(divider);
    
    // Usar componente con validación automática
    const botonContinuar = crearBotonContinuar({
      pasoActualId: 'desglose',
      pasoSiguienteNum: 4,
      pasoSiguienteNombre: 'Personajes',
      onContinuar: async () => {
        // Guardar paso_actual antes de navegar
        this.proyecto.paso_actual = 'personajes';
        await updateSession(this.sessionId, { paso_actual: 'personajes' });
        setProject(this.proyecto);
      }
    });

    this.container.appendChild(botonContinuar);
  }
}
