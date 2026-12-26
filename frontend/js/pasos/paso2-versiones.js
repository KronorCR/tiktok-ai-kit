/**
 * Paso 2: Elegir Versión
 * Genera ideas, expande la elegida y genera 3 versiones de historia
 */

import TarjetaIdea from '../components/tarjeta-idea.js';
import TarjetaVersion from '../components/tarjeta-version.js';
import LoadingSpinner from '../components/loading-spinner.js';
import { generarIdeas, expandirIdea, generarVersiones } from '../api.js';
import { getState, setState } from '../state.js';

class Paso2Versiones {
    constructor() {
        this.ideas = [];
        this.ideaSeleccionada = null;
        this.ficha = null;
        this.versiones = [];
        this.versionSeleccionada = null;
        this.estadoActual = 'inicial'; // inicial, ideas, expandiendo, versiones, completado
    }

    async init() {
        this.render();
        this.attachEventListeners();
        
        // Auto-iniciar generación de ideas
        await this.generarIdeasInicial();
    }

    render() {
        const container = document.getElementById('paso2-contenido');
        if (!container) {
            console.error('Contenedor paso2-contenido no encontrado');
            return;
        }

        container.innerHTML = `
            <div class="paso-header">
                <h2>Elige tu Historia</h2>
                <p class="paso-descripcion">
                    Selecciona una idea y elige la versión que más te guste
                </p>
            </div>

            <div id="paso2-contenido-dinamico">
                <!-- Contenido dinámico según estado -->
            </div>

            <div class="paso-navegacion" style="display: none;">
                <button id="btnAnteriorPaso2" class="btn btn-secundario">
                    ⬅ Anterior
                </button>
                <button id="btnSiguientePaso2" class="btn btn-primario" disabled>
                    Siguiente ➡
                </button>
            </div>
        `;
    }

    attachEventListeners() {
        // Navegación (se habilita cuando llegue al final)
        document.getElementById('btnAnteriorPaso2')?.addEventListener('click', () => {
            this.irAPasoAnterior();
        });

        document.getElementById('btnSiguientePaso2')?.addEventListener('click', () => {
            this.irASiguientePaso();
        });
    }

    async generarIdeasInicial() {
        const state = getState();
        const estilo = state.estilo;

        if (!estilo) {
            this.mostrarError('No se ha seleccionado un estilo. Vuelve al paso anterior.');
            return;
        }

        this.estadoActual = 'generando_ideas';
        this.mostrarLoading('Generando 3 ideas con IA...', '5-10 segundos', false);

        try {
            const response = await generarIdeas(estilo.nombre);
            this.ideas = response.ideas;
            
            setState({ ideas: this.ideas });
            
            this.estadoActual = 'ideas';
            this.renderizarIdeas();
        } catch (error) {
            console.error('Error generando ideas:', error);
            this.mostrarError(
                'No se pudieron generar las ideas. Por favor, intenta de nuevo.',
                () => this.generarIdeasInicial()
            );
        }
    }

    renderizarIdeas() {
        const contenedor = document.getElementById('paso2-contenido-dinamico');
        
        contenedor.innerHTML = `
            <div class="paso2-seccion">
                <h3 class="paso2-seccion-titulo">Elige una idea para tu historia</h3>
                <div id="ideasGrid" class="ideas-grid">
                    <!-- Tarjetas se insertan aquí -->
                </div>
            </div>
        `;

        const grid = document.getElementById('ideasGrid');
        
        this.ideas.forEach((idea, index) => {
            const tarjeta = new TarjetaIdea(idea, index, (ideaSelec, idx) => {
                this.seleccionarIdea(ideaSelec, idx);
            });
            grid.appendChild(tarjeta.render());
        });
    }

    async seleccionarIdea(idea, index) {
        this.ideaSeleccionada = idea;
        setState({ idea_seleccionada: idea });

        // Esperar un momento para feedback visual
        await new Promise(resolve => setTimeout(resolve, 300));

        // Expandir idea a ficha completa
        await this.expandirIdeaAFicha();
    }

    async expandirIdeaAFicha() {
        this.estadoActual = 'expandiendo';
        this.mostrarLoading('Expandiendo tu idea...', '10-15 segundos', true);

        const state = getState();
        const estilo = state.estilo;
        const duracion = state.duracion_s || 72;

        try {
            const response = await expandirIdea(
                this.ideaSeleccionada,
                estilo,
                duracion
            );
            
            this.ficha = response.ficha;
            setState({ ficha: this.ficha });

            // Ahora generar 3 versiones
            await this.generarVersionesHistoria();
            
        } catch (error) {
            console.error('Error expandiendo idea:', error);
            this.mostrarError(
                'No se pudo expandir la idea. Por favor, intenta con otra idea.',
                () => this.renderizarIdeas()
            );
        }
    }

    async generarVersionesHistoria() {
        this.estadoActual = 'generando_versiones';
        this.mostrarLoading('Generando 3 versiones...', '20-30 segundos', true);

        const state = getState();
        const estilo = state.estilo;
        const modo = state.modo || 'nueva_historia';

        try {
            const response = await generarVersiones(this.ficha, estilo, modo);
            this.versiones = response.versiones;
            
            setState({ versiones: this.versiones });
            
            this.estadoActual = 'versiones';
            this.renderizarVersiones();
            
        } catch (error) {
            console.error('Error generando versiones:', error);
            this.mostrarError(
                'No se pudieron generar las versiones. Por favor, intenta de nuevo.',
                () => this.generarVersionesHistoria()
            );
        }
    }

    renderizarVersiones() {
        const contenedor = document.getElementById('paso2-contenido-dinamico');
        
        contenedor.innerHTML = `
            <div class="paso2-seccion">
                <h3 class="paso2-seccion-titulo">Elige la versión de tu historia</h3>
                <p class="paso2-seccion-descripcion">
                    Cada versión tiene un enfoque narrativo diferente
                </p>
                <div id="versionesGrid" class="versiones-grid">
                    <!-- Tarjetas se insertan aquí -->
                </div>
            </div>
        `;

        const grid = document.getElementById('versionesGrid');
        
        this.versiones.forEach((version, index) => {
            const tarjeta = new TarjetaVersion(version, index, (versionSelec, idx) => {
                this.seleccionarVersion(versionSelec, idx);
            });
            grid.appendChild(tarjeta.render());
        });

        // Mostrar navegación
        document.querySelector('.paso-navegacion').style.display = 'flex';
    }

    seleccionarVersion(version, index) {
        this.versionSeleccionada = version;
        setState({ version_seleccionada: version });

        // Habilitar botón siguiente
        document.getElementById('btnSiguientePaso2').disabled = false;
        
        this.estadoActual = 'completado';
        
        console.log('Versión seleccionada:', version);
    }

    mostrarLoading(mensaje, tiempo_estimado, mostrar_progreso) {
        const contenedor = document.getElementById('paso2-contenido-dinamico');
        const spinner = new LoadingSpinner(contenedor, {
            mensaje,
            tiempo_estimado,
            mostrar_progreso
        });
        spinner.mostrar();
        this.spinnerActual = spinner;
    }

    mostrarError(mensaje, onReintentar = null) {
        const contenedor = document.getElementById('paso2-contenido-dinamico');
        contenedor.innerHTML = `
            <div class="error-mensaje">
                <span class="error-icono">⚠️</span>
                <p>${mensaje}</p>
                ${onReintentar ? `
                    <button class="btn btn-primario" id="btnReintentar">
                        🔄 Reintentar
                    </button>
                ` : ''}
            </div>
        `;

        if (onReintentar) {
            document.getElementById('btnReintentar').addEventListener('click', onReintentar);
        }
    }

    irAPasoAnterior() {
        // Volver al Paso 1 (estilo)
        window.location.href = '/?paso=1';
    }

    irASiguientePaso() {
        if (!this.versionSeleccionada) {
            alert('Por favor selecciona una versión antes de continuar');
            return;
        }

        // Ir al Paso 3 (desglose)
        window.location.href = '/?paso=3';
    }
}

// Inicializar cuando el DOM esté listo
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        const paso2 = new Paso2Versiones();
        paso2.init();
    });
} else {
    const paso2 = new Paso2Versiones();
    paso2.init();
}

export default Paso2Versiones;
