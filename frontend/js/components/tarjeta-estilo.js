/**
 * Componente TarjetaEstilo
 * Tarjeta visual para mostrar un estilo disponible
 */

class TarjetaEstilo {
    constructor(estilo, onSelect) {
        this.estilo = estilo;
        this.onSelect = onSelect;
        this.seleccionada = false;
    }

    render() {
        const tarjeta = document.createElement('div');
        tarjeta.className = 'tarjeta-estilo';
        tarjeta.dataset.estiloId = this.estilo.id;
        
        tarjeta.innerHTML = `
            <div class="tarjeta-estilo-header">
                <div class="tarjeta-estilo-categoria">${this.estilo.categoria}</div>
                <div class="tarjeta-estilo-check">✓</div>
            </div>
            <div class="tarjeta-estilo-contenido">
                <h3 class="tarjeta-estilo-titulo">${this.estilo.nombre}</h3>
                <p class="tarjeta-estilo-descripcion">${this.estilo.descripcion}</p>
                <div class="tarjeta-estilo-ejemplos">
                    <span class="tarjeta-estilo-ejemplos-label">Ejemplos:</span>
                    ${this.estilo.ejemplos.map(ej => `<span class="tarjeta-estilo-ejemplo">${ej}</span>`).join('')}
                </div>
            </div>
        `;

        // Event listener para selección
        tarjeta.addEventListener('click', () => {
            this.seleccionar();
            if (this.onSelect) {
                this.onSelect(this.estilo);
            }
        });

        this.element = tarjeta;
        return tarjeta;
    }

    seleccionar() {
        // Deseleccionar todas las demás tarjetas
        document.querySelectorAll('.tarjeta-estilo').forEach(t => {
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

export default TarjetaEstilo;
