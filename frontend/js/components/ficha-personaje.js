/**
 * FichaPersonaje - Componente para mostrar y editar ficha de personaje
 */

export class FichaPersonaje {
  constructor(personaje, indice, onChange) {
    this.personaje = personaje;
    this.indice = indice;
    this.onChange = onChange; // callback cuando se edita algún campo
  }

  /**
   * Renderizar ficha completa del personaje
   * @returns {HTMLElement}
   */
  render() {
    const ficha = document.createElement('div');
    ficha.className = 'ficha-personaje';
    ficha.setAttribute('data-indice', this.indice);
    
    ficha.innerHTML = `
      <div class="ficha-header">
        <div class="personaje-info">
          <h3 class="personaje-nombre" contenteditable="true" data-field="nombre">
            ${this.escapeHtml(this.personaje.nombre || `Personaje ${this.indice + 1}`)}
          </h3>
          <select class="personaje-rol" data-field="rol">
            <option value="protagonista" ${this.personaje.rol === 'protagonista' ? 'selected' : ''}>Protagonista</option>
            <option value="antagonista" ${this.personaje.rol === 'antagonista' ? 'selected' : ''}>Antagonista</option>
            <option value="secundario" ${this.personaje.rol === 'secundario' ? 'selected' : ''}>Secundario</option>
          </select>
        </div>
        <button class="btn-colapsar" title="Colapsar/Expandir">
          <span class="icono-colapsar">▼</span>
        </button>
      </div>

      <div class="ficha-contenido">
        <div class="seccion">
          <label class="seccion-titulo">Resumen narrativo</label>
          <div class="campo-editable" 
               contenteditable="true" 
               data-field="resumen_narrativo"
               data-placeholder="1-2 líneas sobre quién es y qué función cumple">
            ${this.escapeHtml(this.personaje.resumen_narrativo || '')}
          </div>
        </div>

        <div class="seccion-grupo">
          <div class="seccion">
            <label class="seccion-titulo">Apariencia física</label>
            ${this.renderApariencia()}
          </div>

          <div class="seccion">
            <label class="seccion-titulo">Vestuario y accesorios</label>
            ${this.renderVestuario()}
          </div>
        </div>

        <div class="seccion">
          <label class="seccion-titulo">Expresiones y gestos</label>
          ${this.renderExpresiones()}
        </div>

        <div class="seccion-destacada">
          <label class="seccion-titulo">🔒 Ancla de consistencia</label>
          <div class="campo-editable ancla" 
               contenteditable="true" 
               data-field="ancla_consistencia"
               data-placeholder="Bloque compacto de 35-60 palabras con rasgos fijos + estilo">
            ${this.escapeHtml(this.personaje.ancla_consistencia || '')}
          </div>
          <div class="palabra-cuenta">${this.contarPalabras(this.personaje.ancla_consistencia || '')} palabras</div>
        </div>

        <div class="seccion">
          <label class="seccion-titulo">Reglas de continuidad</label>
          ${this.renderReglas()}
        </div>

        <div class="seccion-prompt">
          <label class="seccion-titulo">🎨 Prompt visual final</label>
          <div class="prompt-box">
            <code>${this.escapeHtml(this.personaje.prompt_visual_final || 'Se generará automáticamente al guardar')}</code>
          </div>
          <button class="btn-copiar-prompt" data-indice="${this.indice}">
            📋 Copiar prompt
          </button>
        </div>
      </div>
    `;

    this.attachEventListeners(ficha);
    return ficha;
  }

  /**
   * Renderizar sección de apariencia
   */
  renderApariencia() {
    const ap = this.personaje.apariencia || {};
    return `
      <div class="campo-grupo">
        <div class="campo-item">
          <span class="campo-label">Edad aparente:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.edad_aparente">
            ${this.escapeHtml(ap.edad_aparente || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Complexión:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.complexion">
            ${this.escapeHtml(ap.complexion || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Rostro:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.rostro">
            ${this.escapeHtml(ap.rostro || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Ojos:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.ojos">
            ${this.escapeHtml(ap.ojos || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Cabello:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.cabello">
            ${this.escapeHtml(ap.cabello || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Tono de piel:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.tono_piel">
            ${this.escapeHtml(ap.tono_piel || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Rasgos distintivos:</span>
          <div class="campo-editable" contenteditable="true" data-field="apariencia.rasgos_distintivos">
            ${this.escapeHtml(ap.rasgos_distintivos || '')}
          </div>
        </div>
      </div>
    `;
  }

  /**
   * Renderizar sección de vestuario
   */
  renderVestuario() {
    const vest = this.personaje.vestuario || {};
    return `
      <div class="campo-grupo">
        <div class="campo-item campo-completo">
          <span class="campo-label">Prendas:</span>
          <div class="campo-editable" contenteditable="true" data-field="vestuario.prendas">
            ${this.escapeHtml(vest.prendas || '')}
          </div>
        </div>
        <div class="campo-item campo-completo">
          <span class="campo-label">Accesorios:</span>
          <div class="campo-editable" contenteditable="true" data-field="vestuario.accesorios">
            ${this.escapeHtml(vest.accesorios || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Paleta de colores:</span>
          <div class="campo-editable" contenteditable="true" data-field="vestuario.paleta_str">
            ${this.escapeHtml(this.paletaToString(vest.paleta) || '')}
          </div>
        </div>
        <div class="campo-item">
          <span class="campo-label">Texturas:</span>
          <div class="campo-editable" contenteditable="true" data-field="vestuario.texturas">
            ${this.escapeHtml(vest.texturas || '')}
          </div>
        </div>
      </div>
    `;
  }

  /**
   * Renderizar sección de expresiones
   */
  renderExpresiones() {
    const expr = this.personaje.expresiones || {};
    return `
      <div class="campo-grupo">
        <div class="campo-item campo-completo">
          <span class="campo-label">Expresión base:</span>
          <div class="campo-editable" contenteditable="true" data-field="expresiones.base">
            ${this.escapeHtml(expr.base || '')}
          </div>
        </div>
        <div class="campo-item campo-completo">
          <span class="campo-label">Gestos característicos:</span>
          <div class="campo-editable" contenteditable="true" data-field="expresiones.gestos">
            ${this.escapeHtml(expr.gestos || '')}
          </div>
        </div>
        <div class="campo-item campo-completo">
          <span class="campo-label">Postura:</span>
          <div class="campo-editable" contenteditable="true" data-field="expresiones.postura">
            ${this.escapeHtml(expr.postura || '')}
          </div>
        </div>
      </div>
    `;
  }

  /**
   * Renderizar reglas de continuidad
   */
  renderReglas() {
    const reglas = this.personaje.reglas_continuidad || [];
    return `
      <div class="reglas-lista">
        ${reglas.map((regla, i) => `
          <div class="regla-item">
            <div class="regla-texto" contenteditable="true" data-field="reglas_continuidad.${i}">
              ${this.escapeHtml(regla)}
            </div>
            <button class="btn-eliminar-regla" data-indice="${i}">×</button>
          </div>
        `).join('')}
        <button class="btn-agregar-regla">+ Agregar regla</button>
      </div>
    `;
  }

  /**
   * Adjuntar event listeners
   */
  attachEventListeners(ficha) {
    // Colapsar/Expandir
    const btnColapsar = ficha.querySelector('.btn-colapsar');
    btnColapsar.addEventListener('click', () => {
      ficha.classList.toggle('colapsada');
    });

    // Edición de campos
    const camposEditables = ficha.querySelectorAll('[contenteditable="true"]');
    camposEditables.forEach(campo => {
      campo.addEventListener('blur', () => {
        this.handleFieldChange(campo);
      });

      // Actualizar contador de palabras en ancla
      if (campo.dataset.field === 'ancla_consistencia') {
        campo.addEventListener('input', () => {
          const palabras = this.contarPalabras(campo.textContent);
          const contador = ficha.querySelector('.palabra-cuenta');
          if (contador) {
            contador.textContent = `${palabras} palabras`;
            contador.classList.toggle('palabras-ok', palabras >= 35 && palabras <= 60);
            contador.classList.toggle('palabras-warning', palabras < 35 || palabras > 60);
          }
        });
      }
    });

    // Select de rol
    const selectRol = ficha.querySelector('.personaje-rol');
    selectRol.addEventListener('change', (e) => {
      this.setNestedValue(this.personaje, 'rol', e.target.value);
      this.onChange(this.indice, this.personaje);
    });

    // Botón copiar prompt
    const btnCopiar = ficha.querySelector('.btn-copiar-prompt');
    btnCopiar.addEventListener('click', () => {
      this.copiarPrompt(ficha);
    });

    // Agregar regla
    const btnAgregarRegla = ficha.querySelector('.btn-agregar-regla');
    btnAgregarRegla.addEventListener('click', () => {
      this.agregarRegla(ficha);
    });

    // Eliminar reglas
    const btnsEliminarRegla = ficha.querySelectorAll('.btn-eliminar-regla');
    btnsEliminarRegla.forEach(btn => {
      btn.addEventListener('click', (e) => {
        const indiceRegla = parseInt(e.target.dataset.indice);
        this.eliminarRegla(ficha, indiceRegla);
      });
    });
  }

  /**
   * Manejar cambio en un campo
   */
  handleFieldChange(campo) {
    const field = campo.dataset.field;
    const value = campo.textContent.trim();
    
    this.setNestedValue(this.personaje, field, value);
    this.onChange(this.indice, this.personaje);
  }

  /**
   * Setear valor en objeto anidado (ej: "apariencia.ojos" -> personaje.apariencia.ojos)
   */
  setNestedValue(obj, path, value) {
    const parts = path.split('.');
    let current = obj;
    
    for (let i = 0; i < parts.length - 1; i++) {
      if (!current[parts[i]]) {
        current[parts[i]] = {};
      }
      current = current[parts[i]];
    }
    
    current[parts[parts.length - 1]] = value;
  }

  /**
   * Agregar nueva regla de continuidad
   */
  agregarRegla(ficha) {
    if (!this.personaje.reglas_continuidad) {
      this.personaje.reglas_continuidad = [];
    }
    
    this.personaje.reglas_continuidad.push('Nueva regla de continuidad');
    this.onChange(this.indice, this.personaje);
    
    // Re-renderizar sección de reglas
    const seccionReglas = ficha.querySelector('.reglas-lista').parentElement;
    seccionReglas.querySelector('.reglas-lista').outerHTML = this.renderReglas();
    
    // Re-attachear listeners para nuevos botones
    this.attachEventListeners(ficha);
  }

  /**
   * Eliminar regla de continuidad
   */
  eliminarRegla(ficha, indiceRegla) {
    this.personaje.reglas_continuidad.splice(indiceRegla, 1);
    this.onChange(this.indice, this.personaje);
    
    // Re-renderizar sección de reglas
    const seccionReglas = ficha.querySelector('.reglas-lista').parentElement;
    seccionReglas.querySelector('.reglas-lista').outerHTML = this.renderReglas();
    
    // Re-attachear listeners
    this.attachEventListeners(ficha);
  }

  /**
   * Copiar prompt al portapapeles
   */
  async copiarPrompt(ficha) {
    const prompt = this.personaje.prompt_visual_final || '';
    
    try {
      await navigator.clipboard.writeText(prompt);
      
      // Feedback visual
      const btn = ficha.querySelector('.btn-copiar-prompt');
      const textoOriginal = btn.textContent;
      btn.textContent = '✓ Copiado';
      btn.classList.add('copiado');
      
      setTimeout(() => {
        btn.textContent = textoOriginal;
        btn.classList.remove('copiado');
      }, 2000);
    } catch (err) {
      alert('No se pudo copiar el prompt');
    }
  }

  /**
   * Convertir array de colores a string
   */
  paletaToString(paleta) {
    if (!paleta || !Array.isArray(paleta)) return '';
    return paleta.join(', ');
  }

  /**
   * Contar palabras en texto
   */
  contarPalabras(texto) {
    if (!texto) return 0;
    return texto.trim().split(/\s+/).length;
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
