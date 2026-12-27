/**
 * Paso 0: Configuración inicial (modo, idioma, duración)
 * Replica src/ui/pasos_inicio.py líneas 342-840
 */

import { updateSession } from '../api.js';
import { getProject, setProject, getSessionId } from '../state.js';
import { SliderDuracion } from '../components/slider-duracion.js';
import { HeroParticles } from '../components/hero-particles.js';

export class Paso0Inicio {
    constructor(container) {
    this.container = container;
    this.sessionId = getSessionId();
    this.proyecto = getProject() || {}; // Fallback a objeto vac�o
    this.slider = null;
    this.heroParticles = null;
  }

  /**
   * Renderizar todo el Paso 0
   */
  render() {
    this.container.innerHTML = '';
    
    // Hero
    this._renderHero();
    
    // Título de configuración
    const title = document.createElement('p');
    title.textContent = 'Configura tu video en 3 pasos (todo visible):';
    title.className = 'step-description';
    this.container.appendChild(title);
    
    // Tarjetas de modo (3 columnas)
    this._renderModoCards();
    
    // Separador
    const divider1 = document.createElement('hr');
    divider1.className = 'divider';
    this.container.appendChild(divider1);
    
    // Selector de idioma
    this._renderIdiomaSelector();
    
    // Separador
    const divider2 = document.createElement('hr');
    divider2.className = 'divider';
    this.container.appendChild(divider2);
    
    // Slider de duración
    this._renderDuracionSlider();
    
    // Separador
    const divider3 = document.createElement('hr');
    divider3.className = 'divider';
    this.container.appendChild(divider3);
    
    // Botón Continuar
    this._renderContinuarButton();
  }

  /**
   * Hero inicial (replica render_hero_inicio de theme.py)
   */
  _renderHero() {
    const hero = document.createElement('div');
    hero.className = 'hero-inicio';
    hero.innerHTML = `
      <div class="hero-inicio__eyebrow">
        <span class="hero-inicio__dot" aria-hidden="true"></span>
        Estudio de Producción Vertical · 9:16
      </div>
      <h1 class="hero-inicio__title">De una idea a tu próximo TikTok viral, escena por escena</h1>
      <p class="hero-inicio__sub">Elige tu punto de partida abajo. La IA mantiene coherencia visual, personajes y ritmo listos para producir.</p>
    `;
    this.container.appendChild(hero);
    
    // Inicializar canvas de partículas
    this.heroParticles = new HeroParticles(hero);
  }

  /**
   * Tarjetas de modo: Nueva historia, Remake, Segunda parte
   */
  _renderModoCards() {
    const MODOS_INFO = {
      nueva_historia: {
        icono: '✨',
        titulo: 'Nueva historia',
        descripcion: 'Crea una historia original desde cero con tu idea.',
        requiere: 'Tu idea (obligatoria)'
      },
      remake: {
        icono: '🔄',
        titulo: 'Remake',
        descripcion: 'Adapta un video existente con cambios creativos.',
        requiere: 'Video de referencia'
      },
      segunda_parte: {
        icono: '➕',
        titulo: 'Segunda parte',
        descripcion: 'Continúa una historia que ya empezaste.',
        requiere: 'Video de la primera parte'
      }
    };

    const grid = document.createElement('div');
    grid.className = 'modo-grid';

    for (const [modo, info] of Object.entries(MODOS_INFO)) {
      const card = this._createModoCard(modo, info);
      grid.appendChild(card);
    }

    this.container.appendChild(grid);
  }

  /**
   * Crear tarjeta de modo individual
   */
  _createModoCard(modo, info) {
    const modoActual = this.proyecto?.modo || null;
    const esActivo = modoActual === modo;

    const card = document.createElement('div');
    card.className = `modo-card ${esActivo ? 'activo' : ''}`;
    
    // Header
    const header = document.createElement('div');
    header.className = 'card-header';
    header.innerHTML = `
      <h3>${info.icono} ${info.titulo}</h3>
      <p>${info.descripcion}</p>
      <span class="requisito">Requisito: <strong>${info.requiere}</strong></span>
    `;
    card.appendChild(header);

    // Badge activo
    if (esActivo) {
      const badge = document.createElement('div');
      badge.className = 'badge-activo';
      badge.textContent = 'Modo seleccionado actualmente';
      card.appendChild(badge);
    }

    // Contenido específico por modo
    if (modo === 'nueva_historia') {
      this._addNuevaHistoriaContent(card, esActivo);
    } else if (modo === 'remake') {
      this._addRemakeContent(card, esActivo);
    } else if (modo === 'segunda_parte') {
      this._addSegundaParteContent(card, esActivo);
    }

    return card;
  }

  /**
   * Contenido de tarjeta "Nueva historia"
   */
  _addNuevaHistoriaContent(card, esActivo) {
    const idea = this.proyecto?.idea_inicial || '';
    
    // Textarea para idea
    const textarea = document.createElement('textarea');
    textarea.className = 'idea-textarea';
    textarea.placeholder = 'Ej. Una zanahoria descubre que su vecino es espía...';
    textarea.rows = 4;
    textarea.value = idea;
    textarea.addEventListener('input', (e) => {
      // Guardar en memoria temporal (no al backend aún)
      if (!this.proyecto) this.proyecto = {};
      this.proyecto.idea_inicial = e.target.value;
    });
    card.appendChild(textarea);

    // Botón "💡 Sugiéreme 3 ideas"
    const btnSugerir = document.createElement('button');
    btnSugerir.className = 'btn-elegir btn-secondary';
    btnSugerir.textContent = '💡 Sugiéreme 3 ideas';
    btnSugerir.style.marginBottom = '8px';
    btnSugerir.addEventListener('click', async () => {
      await this._sugerirIdeas(card, textarea);
    });
    card.appendChild(btnSugerir);

    // Contenedor para sugerencias (se llena dinámicamente)
    const sugerenciasContainer = document.createElement('div');
    sugerenciasContainer.className = 'sugerencias-container';
    card.appendChild(sugerenciasContainer);

    // Botón "Elegir Nueva historia"
    const btnElegir = document.createElement('button');
    btnElegir.className = `btn-elegir ${esActivo ? 'btn-primary' : 'btn-secondary'}`;
    btnElegir.textContent = 'Elegir Nueva historia';
    btnElegir.addEventListener('click', async () => {
      const ideaTexto = textarea.value.trim();
      if (!ideaTexto) {
        alert('⚠️ Escribe una idea antes de continuar. Sin idea no hay historia.');
        return;
      }
      await this._seleccionarModo('nueva_historia', { idea_inicial: ideaTexto });
    });
    card.appendChild(btnElegir);

    // Botón "✨ Expandir idea → ficha" (solo si modo activo + hay idea)
    if (esActivo && idea.trim()) {
      const btnExpandir = document.createElement('button');
      btnExpandir.className = 'btn-elegir btn-secondary';
      btnExpandir.textContent = '✨ Expandir idea → ficha';
      btnExpandir.style.marginTop = '8px';
      btnExpandir.title = 'Genera personajes, hook, arco y beats desde tu premisa';
      btnExpandir.addEventListener('click', async () => {
        await this._expandirIdea(textarea.value.trim());
      });
      card.appendChild(btnExpandir);
    }

    // Formulario editable de ficha expandida (si existe)
    const fichaExp = this.proyecto?.ficha_expandida;
    if (fichaExp && esActivo) {
      this._renderFichaExpandida(card, fichaExp);
    }
  }

  /**
   * Sugerir 3 ideas usando LLM
   */
  async _sugerirIdeas(card, textarea) {
    try {
      // Mostrar loading
      const loading = document.createElement('div');
      loading.className = 'loading-spinner';
      loading.textContent = '⏳ Generando ideas...';
      card.appendChild(loading);

      // Obtener estilo actual
      const estiloNombre = this.proyecto?.estilo_data?.nombre || 'animales marinos';

      // Llamar endpoint
      const response = await fetch('/api/historia/generar-ideas', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ estilo_nombre: estiloNombre })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      const ideas = data.ideas || [];

      // Remover loading
      loading.remove();

      // Renderizar sugerencias
      const container = card.querySelector('.sugerencias-container');
      if (!container) return;

      container.innerHTML = '';
      
      if (ideas.length === 0) {
        container.innerHTML = '<p class="caption">No se pudieron generar ideas. Intenta de nuevo.</p>';
        return;
      }

      const titulo = document.createElement('p');
      titulo.className = 'caption';
      titulo.textContent = '**Elige una idea:**';
      titulo.style.marginTop = '12px';
      titulo.style.fontWeight = '600';
      container.appendChild(titulo);

      ideas.forEach((ideaTexto, idx) => {
        const btn = document.createElement('button');
        btn.className = 'btn-idea-sugerida';
        btn.textContent = ideaTexto;
        btn.addEventListener('click', () => {
          // Poner idea en textarea
          textarea.value = ideaTexto;
          this.proyecto.idea_inicial = ideaTexto;
          // Limpiar sugerencias
          container.innerHTML = '';
        });
        container.appendChild(btn);
      });

    } catch (err) {
      console.error('Error sugiriendo ideas:', err);
      alert('No se pudieron generar ideas. Intenta de nuevo.');
      // Remover loading si existe
      const loading = card.querySelector('.loading-spinner');
      if (loading) loading.remove();
    }
  }

  /**
   * Contenido de tarjeta "Remake"
   */
  _addRemakeContent(card, esActivo) {
    const videoRefKey = 'video_remake_temp';
    const videoRef = this.proyecto?.video_referencia || sessionStorage.getItem(videoRefKey);
    
    // Input de archivo
    const fileInput = document.createElement('input');
    fileInput.type = 'file';
    fileInput.accept = 'video/mp4,video/mov,video/webm,video/avi';
    fileInput.className = 'file-input';
    
    // Si ya hay video, mostrar nombre
    if (videoRef) {
      const fileName = videoRef.split('/').pop() || videoRef;
      const label = document.createElement('div');
      label.className = 'file-label';
      label.textContent = `Archivo: ${fileName}`;
      card.appendChild(label);
    }
    
    // Contenedor de errores inline
    const errorContainer = document.createElement('div');
    errorContainer.className = 'inline-error-container';
    
    fileInput.addEventListener('change', async (e) => {
      const file = e.target.files[0];
      
      // Limpiar errores previos
      errorContainer.innerHTML = '';
      
      if (file) {
        // Validar formato
        const validFormats = ['video/mp4', 'video/quicktime', 'video/webm', 'video/x-msvideo'];
        if (!validFormats.includes(file.type)) {
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = '⚠️ El archivo debe ser un video MP4, MOV, WEBM o AVI';
          errorContainer.appendChild(error);
          fileInput.value = ''; // Limpiar input inválido
          return;
        }
        
        // Validar tamaño (máx 500MB)
        const maxSize = 500 * 1024 * 1024; // 500MB en bytes
        if (file.size > maxSize) {
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = `⚠️ El video es demasiado grande (${(file.size / (1024 * 1024)).toFixed(1)}MB). Máximo permitido: 500MB`;
          errorContainer.appendChild(error);
          fileInput.value = ''; // Limpiar input inválido
          return;
        }
        
        // Mostrar loading
        const loading = document.createElement('p');
        loading.className = 'form-info';
        loading.textContent = `⏳ Subiendo ${file.name}...`;
        errorContainer.appendChild(loading);
        fileInput.disabled = true;
        
        try {
          const formData = new FormData();
          formData.append('file', file);
          
          const uploadResponse = await fetch('/api/session/upload-video', {
            method: 'POST',
            body: formData
          });
          
          if (!uploadResponse.ok) {
            const errorData = await uploadResponse.json();
            throw new Error(errorData.detail || `HTTP ${uploadResponse.status}`);
          }
          
          const uploadData = await uploadResponse.json();
          
          sessionStorage.setItem(videoRefKey, uploadData.filename);
          this.proyecto = this.proyecto || {};
          this.proyecto.video_referencia = uploadData.filename;
          
          console.log('Video subido:', uploadData.filename);
          
          this.render();
        } catch (uploadError) {
          console.error('Error subiendo video:', uploadError);
          errorContainer.innerHTML = '';
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = `❌ Error: ${uploadError.message}`;
          errorContainer.appendChild(error);
          fileInput.value = '';
          fileInput.disabled = false;
        }
      }
    });
    card.appendChild(fileInput);
    card.appendChild(errorContainer);

    // Indicador de requisito
    const videoOk = !!videoRef;
    const indicator = document.createElement('div');
    indicator.className = videoOk ? 'indicator-success' : 'indicator-warning';
    indicator.textContent = videoOk ? '✅ Video listo' : '📎 Sube un video para continuar';
    card.appendChild(indicator);

    // Botón "Elegir Remake" - SIEMPRE HABILITADO, valida al hacer clic
    const btnElegir = document.createElement('button');
    btnElegir.className = `btn-elegir ${esActivo ? 'btn-primary' : 'btn-secondary'}`;
    btnElegir.textContent = 'Elegir Remake';
    btnElegir.addEventListener('click', async () => {
      // Validar al hacer clic
      if (!videoRef) {
        // Limpiar errores previos
        errorContainer.innerHTML = '';
        
        const error = document.createElement('p');
        error.className = 'form-error';
        error.textContent = '⚠️ Sube un video primero para continuar con este modo';
        errorContainer.appendChild(error);
        
        // Focus en file input para ayudar al usuario
        fileInput.focus();
        return;
      }
      
      await this._seleccionarModo('remake', { video_referencia: videoRef });
    });
    card.appendChild(btnElegir);
  }

  /**
   * Contenido de tarjeta "Segunda parte"
   */
  _addSegundaParteContent(card, esActivo) {
    const videoRefKey = 'video_segunda_parte_temp';
    const videoRef = this.proyecto?.video_referencia || sessionStorage.getItem(videoRefKey);
    
    // Input de archivo
    const fileInput = document.createElement('input');
    fileInput.type = 'file';
    fileInput.accept = 'video/mp4,video/mov,video/webm,video/avi';
    fileInput.className = 'file-input';
    
    // Si ya hay video, mostrar nombre
    if (videoRef) {
      const fileName = videoRef.split('/').pop() || videoRef;
      const label = document.createElement('div');
      label.className = 'file-label';
      label.textContent = `Archivo: ${fileName}`;
      card.appendChild(label);
    }
    
    // Contenedor de errores inline
    const errorContainer = document.createElement('div');
    errorContainer.className = 'inline-error-container';
    
    fileInput.addEventListener('change', async (e) => {
      const file = e.target.files[0];
      
      // Limpiar errores previos
      errorContainer.innerHTML = '';
      
      if (file) {
        // Validar formato
        const validFormats = ['video/mp4', 'video/quicktime', 'video/webm', 'video/x-msvideo'];
        if (!validFormats.includes(file.type)) {
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = '⚠️ El archivo debe ser un video MP4, MOV, WEBM o AVI';
          errorContainer.appendChild(error);
          fileInput.value = ''; // Limpiar input inválido
          return;
        }
        
        // Validar tamaño (máx 500MB)
        const maxSize = 500 * 1024 * 1024; // 500MB en bytes
        if (file.size > maxSize) {
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = `⚠️ El video es demasiado grande (${(file.size / (1024 * 1024)).toFixed(1)}MB). Máximo permitido: 500MB`;
          errorContainer.appendChild(error);
          fileInput.value = ''; // Limpiar input inválido
          return;
        }
        
        // Mostrar loading
        const loading = document.createElement('p');
        loading.className = 'form-info';
        loading.textContent = `⏳ Subiendo ${file.name}...`;
        errorContainer.appendChild(loading);
        fileInput.disabled = true;
        
        try {
          const formData = new FormData();
          formData.append('file', file);
          
          const uploadResponse = await fetch('/api/session/upload-video', {
            method: 'POST',
            body: formData
          });
          
          if (!uploadResponse.ok) {
            const errorData = await uploadResponse.json();
            throw new Error(errorData.detail || `HTTP ${uploadResponse.status}`);
          }
          
          const uploadData = await uploadResponse.json();
          
          sessionStorage.setItem(videoRefKey, uploadData.filename);
          this.proyecto = this.proyecto || {};
          this.proyecto.video_referencia = uploadData.filename;
          
          console.log('Video subido:', uploadData.filename);
          
          this.render();
        } catch (uploadError) {
          console.error('Error subiendo video:', uploadError);
          errorContainer.innerHTML = '';
          const error = document.createElement('p');
          error.className = 'form-error';
          error.textContent = `❌ Error: ${uploadError.message}`;
          errorContainer.appendChild(error);
          fileInput.value = '';
          fileInput.disabled = false;
        }
      }
    });
    card.appendChild(fileInput);
    card.appendChild(errorContainer);

    // Indicador de requisito
    const videoOk = !!videoRef;
    const indicator = document.createElement('div');
    indicator.className = videoOk ? 'indicator-success' : 'indicator-warning';
    indicator.textContent = videoOk ? '✅ Video listo' : '📎 Sube el video de la primera parte';
    card.appendChild(indicator);

    // Botón "Elegir Segunda parte" - SIEMPRE HABILITADO, valida al hacer clic
    const btnElegir = document.createElement('button');
    btnElegir.className = `btn-elegir ${esActivo ? 'btn-primary' : 'btn-secondary'}`;
    btnElegir.textContent = 'Elegir Segunda parte';
    btnElegir.addEventListener('click', async () => {
      // Validar al hacer clic
      if (!videoRef) {
        // Limpiar errores previos
        errorContainer.innerHTML = '';
        
        const error = document.createElement('p');
        error.className = 'form-error';
        error.textContent = '⚠️ Sube el video de la primera parte para continuar';
        errorContainer.appendChild(error);
        
        // Focus en file input para ayudar al usuario
        fileInput.focus();
        return;
      }
      
      await this._seleccionarModo('segunda_parte', { video_referencia: videoRef });
    });
    card.appendChild(btnElegir);
  }

  /**
   * Selector de idioma (4 tarjetas: es-419, en-US, fr-FR, de-DE)
   */
  _renderIdiomaSelector() {
    const section = document.createElement('div');
    section.className = 'idioma-section';

    const title = document.createElement('h3');
    title.textContent = '2️⃣ ¿En qué idioma quieres tu TikTok?';
    section.appendChild(title);

    const caption = document.createElement('p');
    caption.className = 'caption';
    caption.textContent = 'Diálogos, voces y publicación. El video original puede estar en cualquier idioma.';
    section.appendChild(caption);

    const IDIOMAS_V2 = {
      'es-419': { bandera: '🇲🇽', nombre: 'Español', frase: '🤔 ¡Neta, en serio? ¡Ese es MI pastel! 😤' },
      'en-US': { bandera: '🇺🇸', nombre: 'Inglés', frase: '😂 Bro, for real? That\'s MY cake! 😤' },
      'fr-FR': { bandera: '🇫🇷', nombre: 'Francés', frase: '😅 T\'es sérieux, là ? C\'est mon gâteau ! 😤' },
      'de-DE': { bandera: '🇩🇪', nombre: 'Alemán', frase: '😤 Alter, echt jetzt? Das ist MEIN Kuchen! 😤' }
    };

    const grid = document.createElement('div');
    grid.className = 'idioma-grid';

    const idiomaActual = this.proyecto?.idioma || 'es-419';

    for (const [codigo, data] of Object.entries(IDIOMAS_V2)) {
      const elegido = idiomaActual === codigo;
      
      const card = document.createElement('div');
      card.className = `idioma-card ${elegido ? 'elegido' : ''}`;
      card.innerHTML = `
        <div class="idioma-bandera">${data.bandera}</div>
        <div class="idioma-nombre">${data.nombre}</div>
        <div class="idioma-frase">${data.frase}</div>
        ${elegido ? '<div class="idioma-badge">✓ ELEGIDO</div>' : ''}
      `;

      const btn = document.createElement('button');
      btn.className = 'btn-idioma';
      btn.textContent = elegido ? '✅' : 'Elegir';
      btn.addEventListener('click', async () => {
        await this._seleccionarIdioma(codigo);
      });
      card.appendChild(btn);

      grid.appendChild(card);
    }

    section.appendChild(grid);
    this.container.appendChild(section);
  }

  /**
   * Slider de duración con slider-duracion.js
   */
  _renderDuracionSlider() {
    const section = document.createElement('div');
    section.className = 'duracion-section';

    const title = document.createElement('h3');
    title.textContent = '3️⃣ ¿Qué duración objetivo para tu video?';
    section.appendChild(title);

    // Contenedor para slider
    const sliderContainer = document.createElement('div');
    sliderContainer.id = 'slider-duracion-container';
    section.appendChild(sliderContainer);

    this.container.appendChild(section);

    // Inicializar slider
    const duracionActual = this.proyecto?.duracion_s || 72;
    this.slider = new SliderDuracion(sliderContainer, duracionActual, async (nuevaDuracion) => {
      await this._actualizarDuracion(nuevaDuracion);
    });
    this.slider.render();
  }

  /**
   * Seleccionar modo y guardar en backend
   */
  async _seleccionarModo(modo, extraData = {}) {
    try {
      const updates = {
        modo,
        ...extraData
      };

      await updateSession(this.sessionId, updates);
      
      // Actualizar estado local
      this.proyecto = { ...this.proyecto, ...updates };
      setProject(this.proyecto);
      
      // Re-renderizar
      this.render();
    } catch (err) {
      console.error('Error seleccionando modo:', err);
      alert('Error al guardar. Intenta de nuevo.');
    }
  }

  /**
   * Seleccionar idioma y guardar en backend
   */
  async _seleccionarIdioma(codigo) {
    try {
      await updateSession(this.sessionId, { idioma: codigo });
      
      // Actualizar estado local
      this.proyecto = { ...this.proyecto, idioma: codigo };
      setProject(this.proyecto);
      
      // Re-renderizar
      this.render();
    } catch (err) {
      console.error('Error seleccionando idioma:', err);
      alert('Error al guardar. Intenta de nuevo.');
    }
  }

  /**
   * Actualizar duración y calcular partes sugeridas
   */
  async _actualizarDuracion(nuevaDuracion) {
    try {
      // Calcular partes (réplica de sugerir_partes_paso_0)
      const umbral = 72 * 1.15; // 82.8
      const numPartes = nuevaDuracion <= umbral ? 1 : 2;

      const updates = {
        duracion_s: nuevaDuracion,
        duracion_modo: nuevaDuracion <= 50 ? 'corto' : 'largo',
        num_partes: numPartes
      };

      await updateSession(this.sessionId, updates);
      
      // Actualizar estado local
      this.proyecto = { ...this.proyecto, ...updates };
      setProject(this.proyecto);
      
      console.log(`Duración actualizada: ${nuevaDuracion}s, partes sugeridas: ${numPartes}`);
    } catch (err) {
      console.error('Error actualizando duración:', err);
    }
  }

  /**
   * Botón "Continuar" al final del Paso 0
   */
  _renderContinuarButton() {
    const section = document.createElement('div');
    section.className = 'continuar-section';

    // Validar si puede continuar
    const modo = this.proyecto?.modo;
    const idea = this.proyecto?.idea_inicial;
    const videoRef = this.proyecto?.video_referencia;
    
    let puedeContinar = false;
    let mensajeError = '';

    if (!modo) {
      mensajeError = '⚠️ Elige un modo primero (Nueva historia, Remake o Segunda parte)';
    } else if (modo === 'nueva_historia' && !idea) {
      mensajeError = '⚠️ Escribe una idea para continuar';
    } else if ((modo === 'remake' || modo === 'segunda_parte') && !videoRef) {
      mensajeError = '⚠️ Sube un video primero';
    } else {
      puedeContinar = true;
    }

    // Mensaje de estado
    if (!puedeContinar) {
      const mensaje = document.createElement('div');
      mensaje.className = 'mensaje-advertencia';
      mensaje.textContent = mensajeError;
      section.appendChild(mensaje);
    } else {
      const mensaje = document.createElement('div');
      mensaje.className = 'mensaje-exito';
      mensaje.textContent = '✅ Todo listo para continuar';
      section.appendChild(mensaje);
    }

    // Botón Continuar
    const btnContinuar = document.createElement('button');
    btnContinuar.className = 'btn-continuar';
    btnContinuar.textContent = 'Continuar al Paso 1 (Elegir Estilo) ➡';
    btnContinuar.disabled = !puedeContinar;
    btnContinuar.addEventListener('click', () => {
      // Navegar al Paso 1
      window.mostrarPaso(1);
    });
    section.appendChild(btnContinuar);

    this.container.appendChild(section);
  }

  /**
   * Expandir idea simple a ficha completa con LLM
   */
  async _expandirIdea(idea) {
    try {
      const loading = document.createElement('div');
      loading.className = 'loading-modal';
      loading.innerHTML = '<div class="loading-content"><p>⏳ Expandiendo idea con IA...</p></div>';
      document.body.appendChild(loading);

      // Llamar endpoint
      const response = await fetch('/api/historia/expandir-idea', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea: idea,
          estilo_data: this.proyecto?.estilo_data,
          duracion_s: this.proyecto?.duracion_s || 60
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      const ficha = data.ficha || {};

      // Guardar ficha en proyecto
      this.proyecto.ficha_expandida = ficha;
      await updateSession(this.sessionId, { ficha_expandida: ficha });
      setProject(this.proyecto);

      // Remover loading y re-renderizar
      loading.remove();
      this.render();

    } catch (err) {
      console.error('Error expandiendo idea:', err);
      alert(`No se pudo expandir la idea: ${err.message}`);
      const loading = document.querySelector('.loading-modal');
      if (loading) loading.remove();
    }
  }

  /**
   * Renderizar formulario editable de ficha expandida
   * (Streamlit pasos_inicio.py líneas 494-610)
   */
  _renderFichaExpandida(card, ficha) {
    const divider = document.createElement('hr');
    divider.className = 'divider';
    card.appendChild(divider);

    const titulo = document.createElement('p');
    titulo.className = 'ficha-titulo';
    titulo.textContent = '📋 Ficha generada';
    card.appendChild(titulo);

    const caption = document.createElement('p');
    caption.className = 'caption';
    caption.textContent = '(edita antes de continuar)';
    caption.style.marginBottom = '12px';
    card.appendChild(caption);

    // TODO: Implementar formulario completo con expanders
    // Por ahora solo mostrar resumen
    const resumen = document.createElement('div');
    resumen.className = 'ficha-resumen';
    resumen.innerHTML = `
      <p><strong>Tesis:</strong> ${ficha.tesis_central || '—'}</p>
      <p><strong>Hook:</strong> ${ficha.hook_texto || '—'}</p>
      <p><strong>Personajes:</strong> ${(ficha.personajes || []).length}</p>
      <p><strong>Beats:</strong> ${(ficha.planos || []).length}</p>
    `;
    card.appendChild(resumen);

    // Botón "Guardar cambios en ficha"
    const btnGuardar = document.createElement('button');
    btnGuardar.className = 'btn-elegir btn-primary';
    btnGuardar.textContent = '💾 Guardar cambios en ficha';
    btnGuardar.style.marginTop = '12px';
    btnGuardar.addEventListener('click', async () => {
      // Propagar como ficha_maestra
      this.proyecto.ficha_maestra = this.proyecto.ficha_expandida;
      await updateSession(this.sessionId, { 
        ficha_expandida: this.proyecto.ficha_expandida,
        ficha_maestra: this.proyecto.ficha_expandida
      });
      setProject(this.proyecto);
      alert('✅ Ficha guardada. Ya puedes generar las versiones de historia.');
    });
    card.appendChild(btnGuardar);
  }
}
