/**
 * Componente TarjetaVersion
 * Tarjeta para mostrar una versión de historia generada por LLM
 */

class TarjetaVersion {
    constructor(version, index, onSelect) {
        this.version = version;
        this.index = index;
        this.onSelect = onSelect;
        this.seleccionada = false;
    }

    render() {
        const tarjeta = document.createElement('div');
        tarjeta.className = 'tarjeta-version';
        tarjeta.dataset.versionIndex = this.index;
        
        // Extraer datos de la versión (puede variar según estructura)
        const titulo = this.version.titulo || this.version.gancho || `Versión ${this.index + 1}`;
        const angulo = this.version.angulo || 'Adaptación única';
        const gancho = this.version.gancho || this.version.hook_texto || '';
        const tesis = this.version.tesis || this.version.tesis_central || '';
        const giro = this.version.giro_clave || '';
        
        tarjeta.innerHTML = `
            <div class="tarjeta-version-header">
                <div class="tarjeta-version-numero">Versión ${this.index + 1}</div>
                <div class="tarjeta-version-check">✓</div>
            </div>
            <div class="tarjeta-version-contenido">
                <div class="tarjeta-version-angulo">
                    <span class="tarjeta-version-angulo-label">Enfoque:</span>
                    <span class="tarjeta-version-angulo-valor">${angulo}</span>
                </div>
                <h3 class="tarjeta-version-titulo">${titulo}</h3>
                ${gancho ? `<p class="tarjeta-version-gancho">"${gancho}"</p>` : ''}
                ${tesis ? `<p class="tarjeta-version-tesis">${this.truncar(tesis, 150)}</p>` : ''}
                ${giro ? `
                    <div class="tarjeta-version-giro">
                        <strong>Giro clave:</strong> ${this.truncar(giro, 100)}
                    </div>
                ` : ''}
            </div>
            <div class="tarjeta-version-footer">
                <button class="btn-elegir-version">✓ Elegir esta versión</button>
            </div>
        `;

        // Event listener para selección
        const btnElegir = tarjeta.querySelector('.btn-elegir-version');
        btnElegir.addEventListener('click', (e) => {
            e.stopPropagation();
            this.seleccionar();
            if (this.onSelect) {
                this.onSelect(this.version, this.index);
            }
        });

        // También permitir click en toda la tarjeta
        tarjeta.addEventListener('click', () => {
            this.seleccionar();
            if (this.onSelect) {
                this.onSelect(this.version, this.index);
            }
        });

        this.element = tarjeta;
        return tarjeta;
    }

    truncar(texto, maxLength) {
        if (texto.length <= maxLength) return texto;
        return texto.substring(0, maxLength) + '...';
    }

    seleccionar() {
        // Deseleccionar todas las demás tarjetas
        document.querySelectorAll('.tarjeta-version').forEach(t => {
            t.classList.remove('seleccionada');
        });
        
        // Seleccionar esta tarjeta
        this.element.classList.add('seleccionada');
        this.seleccionada = true;
    }

    deseleccionar() {
        this.element.classList.remove('seleccionada');
        this.seleccionada = false;
    }
}

export default TarjetaVersion;
