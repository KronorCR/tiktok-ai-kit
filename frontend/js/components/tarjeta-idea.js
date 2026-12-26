/**
 * Componente TarjetaIdea
 * Tarjeta para mostrar una idea/premisa generada por LLM
 */

class TarjetaIdea {
    constructor(idea, index, onSelect) {
        this.idea = idea;
        this.index = index;
        this.onSelect = onSelect;
        this.seleccionada = false;
    }

    render() {
        const tarjeta = document.createElement('div');
        tarjeta.className = 'tarjeta-idea';
        tarjeta.dataset.ideaIndex = this.index;
        
        tarjeta.innerHTML = `
            <div class="tarjeta-idea-header">
                <span class="tarjeta-idea-numero">Idea ${this.index + 1}</span>
                <div class="tarjeta-idea-check">✓</div>
            </div>
            <div class="tarjeta-idea-contenido">
                <p class="tarjeta-idea-texto">${this.idea}</p>
            </div>
            <div class="tarjeta-idea-footer">
                <button class="btn-elegir-idea">Elegir esta idea</button>
            </div>
        `;

        // Event listener para selección
        const btnElegir = tarjeta.querySelector('.btn-elegir-idea');
        btnElegir.addEventListener('click', (e) => {
            e.stopPropagation();
            this.seleccionar();
            if (this.onSelect) {
                this.onSelect(this.idea, this.index);
            }
        });

        // También permitir click en toda la tarjeta
        tarjeta.addEventListener('click', () => {
            this.seleccionar();
            if (this.onSelect) {
                this.onSelect(this.idea, this.index);
            }
        });

        this.element = tarjeta;
        return tarjeta;
    }

    seleccionar() {
        // Deseleccionar todas las demás tarjetas
        document.querySelectorAll('.tarjeta-idea').forEach(t => {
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

export default TarjetaIdea;
