/**
 * Paso 1: Elegir Estilo
 * Permite al usuario seleccionar un estilo visual o crear uno propio
 */

import TarjetaEstilo from '../components/tarjeta-estilo.js';
import ModalEstiloPropio from '../components/modal-estilo-propio.js';
import { getState, setState } from '../state.js';

class Paso1Estilo {
    constructor() {
        this.estilos = [];
        this.estiloSeleccionado = null;
        this.modal = null;
    }

    async init() {
        await this.cargarEstilos();
        this.render();
        this.attachEventListeners();
        this.restaurarEstadoPrevio();
    }

    async cargarEstilos() {
        try {
            const response = await fetch('/assets/estilos.json');
            const data = await response.json();
            this.estilos = data.estilos;
        } catch (error) {
            console.error('Error cargando estilos:', error);
            this.mostrarError('No se pudieron cargar los estilos. Recarga la página.');
        }
    }

    render() {
        const container = document.getElementById('paso1-contenido');
        if (!container) {
            console.error('Contenedor paso1-contenido no encontrado');
            return;
        }

        container.innerHTML = `
            <div class="paso-header">
                <h2>Elige el Estilo Visual</h2>
                <p class="paso-descripcion">
                    Selecciona la estética que mejor se adapte a tu historia
                </p>
            </div>

            <div class="estilos-acciones">
                <button id="btnEstiloPropio" class="btn btn-secundario">
                    ✏️ Tu Propio Estilo
                </button>
            </div>

            <div id="estilosGrid" class="estilos-grid">
                <!-- Tarjetas se insertan aquí -->
            </div>

            <div class="paso-navegacion">
                <button id="btnAnteriorPaso1" class="btn btn-secundario">
                    ⬅ Anterior
                </button>
                <button id="btnSiguientePaso1" class="btn btn-primario" disabled>
                    Siguiente ➡
                </button>
            </div>
        `;

        this.renderizarTarjetas();
        this.inicializarModal();
    }

    renderizarTarjetas() {
        const grid = document.getElementById('estilosGrid');
        
        this.estilos.forEach(estilo => {
            const tarjeta = new TarjetaEstilo(estilo, (estiloSeleccionado) => {
                this.seleccionarEstilo(estiloSeleccionado);
            });
            grid.appendChild(tarjeta.render());
        });
    }

    inicializarModal() {
        this.modal = new ModalEstiloPropio((estiloPropio) => {
            this.agregarEstiloPropio(estiloPropio);
        });
    }

    attachEventListeners() {
        // Botón "Tu Propio Estilo"
        document.getElementById('btnEstiloPropio').addEventListener('click', () => {
            this.modal.abrir();
        });

        // Navegación
        document.getElementById('btnAnteriorPaso1').addEventListener('click', () => {
            this.irAPasoAnterior();
        });

        document.getElementById('btnSiguientePaso1').addEventListener('click', () => {
            this.irASiguientePaso();
        });
    }

    seleccionarEstilo(estilo) {
        this.estiloSeleccionado = estilo;
        
        // Guardar en state
        setState({ estilo });

        // Habilitar botón siguiente
        document.getElementById('btnSiguientePaso1').disabled = false;

        console.log('Estilo seleccionado:', estilo);
    }

    agregarEstiloPropio(estiloPropio) {
        // Agregar a la lista
        this.estilos.push(estiloPropio);

        // Limpiar grid y re-renderizar
        const grid = document.getElementById('estilosGrid');
        grid.innerHTML = '';
        this.renderizarTarjetas();

        // Seleccionar automáticamente el estilo propio creado
        setTimeout(() => {
            const tarjetaPropia = document.querySelector(`[data-estilo-id="${estiloPropio.id}"]`);
            if (tarjetaPropia) {
                tarjetaPropia.click();
                tarjetaPropia.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }, 100);
    }

    restaurarEstadoPrevio() {
        const state = getState();
        if (state.estilo) {
            // Buscar y seleccionar la tarjeta correspondiente
            const tarjeta = document.querySelector(`[data-estilo-id="${state.estilo.id}"]`);
            if (tarjeta) {
                tarjeta.click();
            }
        }
    }

    irAPasoAnterior() {
        // Volver al Paso 0 (inicio)
        window.location.href = '/?paso=0';
    }

    irASiguientePaso() {
        if (!this.estiloSeleccionado) {
            alert('Por favor selecciona un estilo antes de continuar');
            return;
        }

        // Ir al Paso 2 (versiones)
        window.location.href = '/?paso=2';
    }

    mostrarError(mensaje) {
        const container = document.getElementById('paso1-contenido');
        container.innerHTML = `
            <div class="error-mensaje">
                <span class="error-icono">⚠️</span>
                <p>${mensaje}</p>
            </div>
        `;
    }
}

// Inicializar cuando el DOM esté listo
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        const paso1 = new Paso1Estilo();
        paso1.init();
    });
} else {
    const paso1 = new Paso1Estilo();
    paso1.init();
}

export default Paso1Estilo;
