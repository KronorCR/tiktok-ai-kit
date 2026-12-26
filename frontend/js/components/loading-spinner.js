/**
 * Componente LoadingSpinner
 * Muestra spinner + mensaje de carga durante operaciones LLM
 */

class LoadingSpinner {
    constructor(container, opciones = {}) {
        this.container = container;
        this.mensaje = opciones.mensaje || 'Cargando...';
        this.tiempo_estimado = opciones.tiempo_estimado || null;
        this.mostrar_progreso = opciones.mostrar_progreso || false;
        this.progreso = 0;
        this.intervalo = null;
    }

    render() {
        const html = `
            <div class="loading-container">
                <div class="loading-spinner"></div>
                <p class="loading-mensaje">${this.mensaje}</p>
                ${this.tiempo_estimado ? `<p class="loading-tiempo">${this.tiempo_estimado}</p>` : ''}
                ${this.mostrar_progreso ? `
                    <div class="loading-progress-bar">
                        <div class="loading-progress-fill" style="width: 0%"></div>
                    </div>
                    <p class="loading-porcentaje">0%</p>
                ` : ''}
            </div>
        `;

        this.container.innerHTML = html;
        this.element = this.container.querySelector('.loading-container');

        if (this.mostrar_progreso) {
            this.iniciarProgresoFake();
        }
    }

    mostrar() {
        this.render();
    }

    ocultar() {
        if (this.intervalo) {
            clearInterval(this.intervalo);
        }
        this.container.innerHTML = '';
    }

    actualizarMensaje(mensaje) {
        this.mensaje = mensaje;
        const mensajeEl = this.element?.querySelector('.loading-mensaje');
        if (mensajeEl) {
            mensajeEl.textContent = mensaje;
        }
    }

    /**
     * Progreso fake basado en tiempo (da sensación de avance)
     * Se acelera al principio, luego ralentiza cerca del 90%
     */
    iniciarProgresoFake() {
        const duracion = 30000; // 30 segundos max
        const inicio = Date.now();
        
        this.intervalo = setInterval(() => {
            const transcurrido = Date.now() - inicio;
            const ratio = transcurrido / duracion;
            
            // Curva logarítmica: rápido al inicio, lento al final
            // Se detiene en 90% para no llegar a 100% antes de terminar
            this.progreso = Math.min(90, Math.floor(90 * Math.log10(1 + ratio * 9)));
            
            this.actualizarProgreso(this.progreso);
        }, 200);
    }

    actualizarProgreso(porcentaje) {
        const fillEl = this.element?.querySelector('.loading-progress-fill');
        const porcentajeEl = this.element?.querySelector('.loading-porcentaje');
        
        if (fillEl) {
            fillEl.style.width = `${porcentaje}%`;
        }
        if (porcentajeEl) {
            porcentajeEl.textContent = `${porcentaje}%`;
        }
    }

    completarProgreso() {
        if (this.intervalo) {
            clearInterval(this.intervalo);
        }
        this.actualizarProgreso(100);
        
        // Ocultar después de 500ms
        setTimeout(() => {
            this.ocultar();
        }, 500);
    }
}

export default LoadingSpinner;
