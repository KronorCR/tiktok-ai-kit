/**
 * Paso 1: Elegir Estilo Visual
 * Replica src/ui/pasos_inicio.py::_render_paso_1_estilo() EXACTO
 */

import { updateSession } from '../api.js';
import { getProject, setProject, getSessionId } from '../state.js';

export class Paso1Estilo {
  constructor(container) {
    this.container = container;
    this.sessionId = getSessionId();
    this.proyecto = getProject() || {};
    this.catalogo = [];
    this.estilosRegulares = [];
    this.modalIdx = 0;
  }

  async render() {
    this.container.innerHTML = '';

    // Cargar catálogo
    await this._cargarCatalogo();

    // Texto intro
    const intro = document.createElement('p');
    intro.className = 'intro-text';
    intro.textContent = 'Explora el catálogo agrupado por categoría, inspecciona cada estilo en detalle o sube el tuyo.';
    this.container.appendChild(intro);

    // Badge de estilo seleccionado
    if (this.proyecto.estilo_id && this.proyecto.estilo_data) {
      const badge = document.createElement('div');
      badge.className = 'badge-estilo-seleccionado';
      badge.textContent = `Estilo seleccionado actualmente: ${this.proyecto.estilo_data.nombre || this.proyecto.estilo_id}`;
      this.container.appendChild(badge);
    }

    // Loop por categorías
    for (const cat of this.catalogo) {
      const regularesCat = (cat.estilos || []).filter(
        e => typeof e === 'object' && !e.requiere_imagen
      );

      if (regularesCat.length === 0) continue;

      // Titulo categoría
      const titulo = document.createElement('h3');
      titulo.className = 'categoria-titulo';
      titulo.textContent = cat.categoria || 'Estilos';
      this.container.appendChild(titulo);

      // Caption categoría
      if (cat.descripcion_categoria) {
        const caption = document.createElement('p');
        caption.className = 'categoria-caption';
        caption.textContent = cat.descripcion_categoria;
        this.container.appendChild(caption);
      }

      // Grid 3 columnas (filas de 3)
      for (let i = 0; i < regularesCat.length; i += 3) {
        const fila = regularesCat.slice(i, i + 3);
        const grid = document.createElement('div');
        grid.className = 'estilo-grid-fila';

        for (const est of fila) {
          const estView = { ...est, categoria: cat.categoria || '' };
          const card = this._crearTarjetaEstilo(estView);
          grid.appendChild(card);
        }

        this.container.appendChild(grid);
      }
    }

    // Separador
    const divider1 = document.createElement('hr');
    divider1.className = 'divider';
    this.container.appendChild(divider1);

    // Tarjeta "Tu propio estilo"
    this._renderTarjetaCustom();

    // Botón continuar (si paso completo)
    if (this._validarPasoCompleto()) {
      const divider2 = document.createElement('hr');
      divider2.className = 'divider';
      this.container.appendChild(divider2);

      const btnContinuar = document.createElement('button');
      btnContinuar.className = 'btn-continuar';
      btnContinuar.textContent = 'Continuar a Paso 2: Historia →';
      btnContinuar.addEventListener('click', async () => {
        this.proyecto.paso_actual = 'historia';
        await updateSession(this.sessionId, { paso_actual: 'historia' });
        setProject(this.proyecto);
        await window.mostrarPaso(2);
      });
      this.container.appendChild(btnContinuar);
    }
  }

  async _cargarCatalogo() {
    try {
      const response = await fetch('/api/catalogo-estilos');
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      
      const data = await response.json();
      this.catalogo = data.categorias || [];

      // Aplanar estilos regulares para modal
      this.estilosRegulares = [];
      for (const cat of this.catalogo) {
        const regulares = (cat.estilos || []).filter(
          e => typeof e === 'object' && !e.requiere_imagen
        );
        for (const est of regulares) {
          this.estilosRegulares.push({ ...est, categoria: cat.categoria || '' });
        }
      }

    } catch (err) {
      console.error('Error cargando catálogo:', err);
      this.container.innerHTML = `<p class="error">No se encontró el catálogo de estilos.</p>`;
    }
  }

  _crearTarjetaEstilo(estilo) {
    const esElegido = this.proyecto.estilo_id === estilo.id;

    const card = document.createElement('div');
    card.className = `estilo-card ${esElegido ? 'estilo-card--elegido' : ''}`;

    // Preview
    const preview = this._renderPreviewEstilo(estilo, 135);
    card.appendChild(preview);

    // Título
    const titulo = document.createElement('div');
    titulo.className = 'estilo-card__titulo';
    titulo.innerHTML = `<strong>${estilo.nombre}</strong>${esElegido ? ' ⭐' : ''}`;
    card.appendChild(titulo);

    // Caption
    const caption = document.createElement('p');
    caption.className = 'estilo-card__caption';
    caption.textContent = estilo.descripcion || '';
    card.appendChild(caption);

    // Chips ideal_para
    if (estilo.ideal_para && estilo.ideal_para.length > 0) {
      const chips = document.createElement('div');
      chips.className = 'estilo-card__chips';
      chips.innerHTML = this._renderChips(estilo.ideal_para);
      card.appendChild(chips);
    }

    // Botón "Ver estilo"
    const btn = document.createElement('button');
    btn.className = `btn-ver-estilo ${esElegido ? 'btn-primary' : 'btn-secondary'}`;
    btn.textContent = '🔍 Ver estilo';
    btn.addEventListener('click', () => {
      const idx = this.estilosRegulares.findIndex(e => e.id === estilo.id);
      this.modalIdx = idx >= 0 ? idx : 0;
      this._mostrarModalEstilo(btn); // Pasar referencia para devolver focus
    });
    card.appendChild(btn);

    return card;
  }

  _renderPreviewEstilo(estilo, altura) {
    // TODO: Buscar imagen real en disco
    // Por ahora renderizar placeholder con gradiente

    const preview = document.createElement('div');
    preview.className = 'estilo-preview';
    preview.style.height = `${altura}px`;

    const categoria = estilo.categoria || 'Realistas';
    const paletas = {
      'Realistas': ['#1F2937', '#6366F1', '🎬'],
      'Animados': ['#8B5CF6', '#EC4899', '🎨'],
      'Materiales': ['#059669', '#D97706', '💎'],
      'Artisticos': ['#DC2626', '#F59E0B', '🖼️'],
      'Fusion': ['#2563EB', '#8B5CF6', '✨']
    };

    const [c1, c2, icono] = paletas[categoria] || paletas['Realistas'];

    preview.style.background = `linear-gradient(135deg, ${c1} 0%, ${c2} 100%)`;
    preview.innerHTML = `
      <div class="estilo-preview__content">
        <div class="estilo-preview__icono">${icono}</div>
        <div class="estilo-preview__nombre">${estilo.nombre}</div>
        <div class="estilo-preview__cat">${categoria}</div>
      </div>
    `;

    return preview;
  }

  _renderChips(tags) {
    return tags.map(tag => `<span class="k-chip">${tag}</span>`).join('');
  }

  _mostrarModalEstilo(abridor = null) {
    const estilo = this.estilosRegulares[this.modalIdx];
    if (!estilo) return;

    // Crear modal overlay
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'modal-titulo-estilo');
    
    modal.innerHTML = `
      <div class="modal-content modal-estilo">
        <div class="modal-header">
          <div>
            <h3 class="modal-titulo" id="modal-titulo-estilo">${estilo.nombre}</h3>
            <p class="modal-caption">Categoría: <strong>${estilo.categoria}</strong></p>
          </div>
          <div class="modal-posicion" aria-live="polite">${this.modalIdx + 1} / ${this.estilosRegulares.length}</div>
        </div>

        <div class="modal-preview">
          ${this._renderPreviewEstilo(estilo, 250).outerHTML}
        </div>

        <div class="modal-seccion">
          <h4>Descripción</h4>
          <p>${estilo.descripcion || '—'}</p>
        </div>

        ${estilo.ideal_para && estilo.ideal_para.length > 0 ? `
          <div class="modal-seccion">
            <h4>Ideal para:</h4>
            <div class="modal-chips">${this._renderChips(estilo.ideal_para)}</div>
          </div>
        ` : ''}

        <div class="modal-seccion">
          <h4>Descripción técnica (<code>style_prompt</code>)</h4>
          <pre class="modal-code">${estilo.style_prompt || '—'}</pre>
        </div>

        ${estilo.negative_rules ? `
          <div class="modal-seccion">
            <h4>Reglas negativas (<code>negative_rules</code>)</h4>
            <pre class="modal-code">${estilo.negative_rules}</pre>
          </div>
        ` : ''}

        <hr class="divider">

        <div class="modal-footer">
          <button class="btn-modal btn-secondary" id="modal-anterior">⬅ Anterior</button>
          <button class="btn-modal btn-primary" id="modal-elegir">✓ Elegir este estilo</button>
          <button class="btn-modal btn-secondary" id="modal-siguiente">Siguiente ➡</button>
        </div>
      </div>
    `;

    document.body.appendChild(modal);

    // Focus trap: obtener elementos focuseables
    const modalContent = modal.querySelector('.modal-content');
    const focusableElements = modalContent.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    // Mover focus al primer botón
    firstFocusable?.focus();

    // Manejar Tab para atrapar focus
    const handleTab = (e) => {
      if (e.key === 'Tab') {
        if (e.shiftKey) {
          if (document.activeElement === firstFocusable) {
            e.preventDefault();
            lastFocusable.focus();
          }
        } else {
          if (document.activeElement === lastFocusable) {
            e.preventDefault();
            firstFocusable.focus();
          }
        }
      }
    };

    // Cerrar modal
    const cerrarModal = () => {
      modal.remove();
      document.removeEventListener('keydown', handleEscape);
      document.removeEventListener('keydown', handleTab);
      // Devolver focus al elemento que abrió el modal
      abridor?.focus();
    };

    // Manejar Escape
    const handleEscape = (e) => {
      if (e.key === 'Escape') {
        cerrarModal();
      }
    };

    document.addEventListener('keydown', handleEscape);
    document.addEventListener('keydown', handleTab);

    // Event listeners
    modal.addEventListener('click', (e) => {
      if (e.target === modal) cerrarModal();
    });

    document.getElementById('modal-anterior').addEventListener('click', () => {
      cerrarModal();
      this.modalIdx = (this.modalIdx - 1 + this.estilosRegulares.length) % this.estilosRegulares.length;
      this._mostrarModalEstilo(abridor);
    });

    document.getElementById('modal-siguiente').addEventListener('click', () => {
      cerrarModal();
      this.modalIdx = (this.modalIdx + 1) % this.estilosRegulares.length;
      this._mostrarModalEstilo(abridor);
    });

    document.getElementById('modal-elegir').addEventListener('click', async () => {
      await this._elegirEstilo(estilo);
      cerrarModal();
      this.render();
    });
  }

  async _elegirEstilo(estilo) {
    try {
      this.proyecto.estilo_id = estilo.id;
      this.proyecto.estilo_custom_imagen = null;
      this.proyecto.estilo_data = estilo;

      await updateSession(this.sessionId, {
        estilo_id: estilo.id,
        estilo_custom_imagen: null,
        estilo_data: estilo,
        pasos_completos: [...new Set([...(this.proyecto.pasos_completos || []), 'estilo'])],
        paso_actual: 'historia'
      });

      setProject(this.proyecto);
    } catch (err) {
      console.error('Error eligiendo estilo:', err);
      alert('Error al guardar. Intenta de nuevo.');
    }
  }

  _renderTarjetaCustom() {
    const esCustomElegido = this.proyecto.estilo_id === 'estilo_propio';

    const seccion = document.createElement('div');
    seccion.className = 'tarjeta-custom-seccion';

    const titulo = document.createElement('h3');
    titulo.className = 'categoria-titulo';
    titulo.textContent = 'Personalizado';
    seccion.appendChild(titulo);

    const card = document.createElement('div');
    card.className = `tarjeta-custom ${esCustomElegido ? 'tarjeta-custom--elegida' : ''}`;

    // Grid 2 columnas
    const grid = document.createElement('div');
    grid.className = 'tarjeta-custom__grid';

    // Columna izquierda
    const colIzq = document.createElement('div');
    colIzq.className = 'tarjeta-custom__col-izq';

    const tituloCustom = document.createElement('h4');
    tituloCustom.textContent = `🎨 Tu propio estilo${esCustomElegido ? ' ✅' : ''}`;
    colIzq.appendChild(tituloCustom);

    const descripCustom = document.createElement('p');
    descripCustom.textContent = 'Sube una imagen de referencia visual y úsala como estilo guía.';
    colIzq.appendChild(descripCustom);

    const chipsCustom = document.createElement('div');
    chipsCustom.innerHTML = this._renderChips(['cualquier género']);
    colIzq.appendChild(chipsCustom);

    // File uploader
    const fileInput = document.createElement('input');
    fileInput.type = 'file';
    fileInput.id = 'estilo-custom-imagen';
    fileInput.name = 'estilo_custom_imagen';
    fileInput.accept = '.png,.jpg,.jpeg,.webp';
    fileInput.className = 'file-input-custom';
    fileInput.addEventListener('change', async (e) => {
      await this._subirImagenCustom(e.target.files[0]);
    });
    colIzq.appendChild(fileInput);

    // Text input notas
    const notasInput = document.createElement('input');
    notasInput.type = 'text';
    notasInput.id = 'estilo-custom-notas';
    notasInput.name = 'estilo_custom_notas';
    notasInput.className = 'input-notas-custom';
    notasInput.placeholder = 'Ej. Ilustración acuarela pastel con bordes dorados';
    notasInput.value = this.proyecto.estilo_custom_notas || '';
    notasInput.addEventListener('input', (e) => {
      this.proyecto.estilo_custom_notas = e.target.value;
    });
    colIzq.appendChild(notasInput);

    grid.appendChild(colIzq);

    // Columna derecha (preview)
    const colDer = document.createElement('div');
    colDer.className = 'tarjeta-custom__col-der';

    const rutaCustom = this.proyecto.estilo_custom_imagen;
    if (rutaCustom) {
      const img = document.createElement('img');
      img.src = rutaCustom;
      img.alt = 'Imagen de referencia';
      img.className = 'imagen-custom-preview';
      colDer.appendChild(img);
    } else {
      const placeholder = this._renderPreviewEstilo(
        { nombre: 'Tu propio estilo', categoria: 'Personalizado' },
        165
      );
      colDer.appendChild(placeholder);
    }

    grid.appendChild(colDer);
    card.appendChild(grid);

    // Botón elegir
    const btnElegir = document.createElement('button');
    btnElegir.className = `btn-elegir-custom ${esCustomElegido ? 'btn-primary' : 'btn-secondary'}`;
    btnElegir.textContent = '✏️ Elegir Tu propio estilo';
    btnElegir.disabled = !rutaCustom;
    btnElegir.addEventListener('click', async () => {
      await this._elegirEstiloCustom();
    });
    card.appendChild(btnElegir);

    seccion.appendChild(card);
    this.container.appendChild(seccion);
  }

  async _subirImagenCustom(file) {
    if (!file) return;

    // TODO: Implementar upload real al backend
    // Por ahora crear URL local
    const url = URL.createObjectURL(file);
    this.proyecto.estilo_custom_imagen = url;

    // Re-renderizar
    this.render();
  }

  async _elegirEstiloCustom() {
    const notas = this.proyecto.estilo_custom_notas || '';
    const customData = {
      id: 'estilo_propio',
      nombre: 'Tu propio estilo',
      descripcion: 'Estilo personalizado con imagen de referencia',
      categoria: 'Personalizado',
      ideal_para: ['cualquier género'],
      custom_notas: notas,
      style_prompt: notas || 'Custom visual style extracted from user reference image'
    };

    this.proyecto.estilo_id = 'estilo_propio';
    this.proyecto.estilo_data = customData;

    await updateSession(this.sessionId, {
      estilo_id: 'estilo_propio',
      estilo_custom_imagen: this.proyecto.estilo_custom_imagen,
      estilo_custom_notas: notas,
      estilo_data: customData,
      pasos_completos: [...new Set([...(this.proyecto.pasos_completos || []), 'estilo'])],
      paso_actual: 'historia'
    });

    setProject(this.proyecto);
    this.render();
  }

  _validarPasoCompleto() {
    return !!(this.proyecto.estilo_id && this.proyecto.estilo_data);
  }
}
