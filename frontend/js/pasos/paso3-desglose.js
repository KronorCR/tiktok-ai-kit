/**
 * Paso 3: Desglose de Escenas
 * Muestra tabla editable de escenas/planos con diálogos
 */

import TablaEscenas from '../components/tabla-escenas.js';
import { getState, setState } from '../state.js';
import { updateSession, getSessionId } from '../api.js';

class Paso3Desglose {
    constructor() {
        this.escenas = [];
        this.tabla = null;
        this.cambiosSinGuardar = false;
    }

    async init() {
        this.cargarDatos();
        this.render();
        this.attachEventListeners();
    }

    cargarDatos() {
        const state = getState();
        
        // Obtener escenas desde la versión elegida o ficha
        if (state.version_seleccionada && state.version_seleccionada.planos) {
            this.escenas = state.version_seleccionada.planos;
        } else if (state.ficha && state.ficha.planos) {
            this.escenas = state.ficha.planos;
        } else {
            this.escenas = [];
        }

        // Si hay escenas editadas previamente guardadas, restaurarlas
        if (state.escenas_editadas) {
            this.escenas = state.escenas_editadas;
        }

        console.log('Escenas cargadas:', this.escenas.length);
    }

    render() {
        const container = document.getElementById('paso3-contenido');
        if (!container) {
            console.error('Contenedor paso3-contenido no encontrado');
            return;
        }

        container.innerHTML = `
            <div class="paso-header">
                <h2>Desglose de Escenas</h2>
                <p class="paso-descripcion">
                    Revisa y edita las escenas y diálogos de tu historia
                </p>
            </div>

            <div class="desglose-info">
                <div class="desglose-info-item">
                    <span class="desglose-info-label">Total de escenas:</span>
                    <span class="desglose-info-valor">${this.escenas.length}</span>
                </div>
                <div class="desglose-info-item">
                    <span class="desglose-info-label">Duración total:</span>
                    <span class="desglose-info-valor">${this.calcularDuracionTotal()}s</span>
                </div>
                <div class="desglose-info-item cambios-indicador" style="display: none;">
                    <span class="desglose-info-label">⚠️</span>
                    <span class="desglose-info-valor">Cambios sin guardar</span>
                </div>
            </div>

            <div class="desglose-acciones">
                <button id="btnGuardarCambios" class="btn btn-success" disabled>
                    💾 Guardar Cambios
                </button>
            </div>

            <div id="tablaEscenasContainer">
                <!-- Tabla se renderiza aquí -->
            </div>

            <div class="paso-navegacion">
                <button id="btnAnteriorPaso3" class="btn btn-secundario">
                    ⬅ Anterior
                </button>
                <button id="btnSiguientePaso3" class="btn btn-primario">
                    Siguiente ➡
                </button>
            </div>
        `;

        this.renderizarTabla();
    }

    renderizarTabla() {
        const container = document.getElementById('tablaEscenasContainer');
        
        if (this.escenas.length === 0) {
            container.innerHTML = `
                <div class="mensaje-vacio">
                    <p>No hay escenas disponibles. Vuelve al paso anterior para generar una versión.</p>
                </div>
            `;
            return;
        }

        this.tabla = new TablaEscenas(this.escenas, (escenasEditadas) => {
            this.onEscenasActualizadas(escenasEditadas);
        });

        container.innerHTML = '';
        container.appendChild(this.tabla.render());
    }

    attachEventListeners() {
        // Guardar cambios
        document.getElementById('btnGuardarCambios')?.addEventListener('click', () => {
            this.guardarCambios();
        });

        // Navegación
        document.getElementById('btnAnteriorPaso3')?.addEventListener('click', () => {
            this.irAPasoAnterior();
        });

        document.getElementById('btnSiguientePaso3')?.addEventListener('click', () => {
            this.irASiguientePaso();
        });

        // Advertencia al salir con cambios sin guardar
        window.addEventListener('beforeunload', (e) => {
            if (this.cambiosSinGuardar) {
                e.preventDefault();
                e.returnValue = 'Tienes cambios sin guardar. ¿Seguro que quieres salir?';
            }
        });
    }

    onEscenasActualizadas(escenasEditadas) {
        this.escenas = escenasEditadas;
        this.cambiosSinGuardar = true;

        // Mostrar indicador de cambios sin guardar
        document.querySelector('.cambios-indicador').style.display = 'flex';
        
        // Habilitar botón guardar
        document.getElementById('btnGuardarCambios').disabled = false;
    }

    async guardarCambios() {
        // Validar antes de guardar
        const validacion = this.tabla.validar();
        
        if (!validacion.valido) {
            alert('Por favor corrige los siguientes errores:\n\n' + validacion.errores.join('\n'));
            return;
        }

        const btnGuardar = document.getElementById('btnGuardarCambios');
        btnGuardar.disabled = true;
        btnGuardar.textContent = '💾 Guardando...';

        try {
            // Guardar en sessionStorage
            setState({ escenas_editadas: this.escenas });

            // Guardar en backend (sesión)
            const sessionId = getSessionId();
            if (sessionId) {
                await updateSession(sessionId, {
                    escenas_editadas: this.escenas
                });
            }

            this.cambiosSinGuardar = false;
            
            // Ocultar indicador
            document.querySelector('.cambios-indicador').style.display = 'none';
            
            // Feedback visual
            btnGuardar.textContent = '✓ Guardado';
            btnGuardar.classList.remove('btn-success');
            btnGuardar.classList.add('btn-secundario');
            
            setTimeout(() => {
                btnGuardar.textContent = '💾 Guardar Cambios';
                btnGuardar.classList.remove('btn-secundario');
                btnGuardar.classList.add('btn-success');
            }, 2000);

            console.log('Cambios guardados exitosamente');

        } catch (error) {
            console.error('Error guardando cambios:', error);
            alert('No se pudieron guardar los cambios. Intenta de nuevo.');
            
            btnGuardar.disabled = false;
            btnGuardar.textContent = '💾 Guardar Cambios';
        }
    }

    calcularDuracionTotal() {
        return this.escenas.reduce((total, escena) => {
            return total + (escena.duracion_s || 0);
        }, 0);
    }

    irAPasoAnterior() {
        if (this.cambiosSinGuardar) {
            if (!confirm('Tienes cambios sin guardar. ¿Quieres volver sin guardar?')) {
                return;
            }
        }

        // Volver al Paso 2 (versiones)
        window.location.href = '/?paso=2';
    }

    irASiguientePaso() {
        if (this.cambiosSinGuardar) {
            alert('Guarda los cambios antes de continuar');
            return;
        }

        // Validar antes de continuar
        const validacion = this.tabla.validar();
        if (!validacion.valido) {
            alert('Por favor corrige los errores en la tabla antes de continuar');
            return;
        }

        // Ir al Paso 4 (futuro: diálogos detallados o producción)
        alert('¡Paso 3 completado! El Paso 4 se implementará próximamente.');
        // window.location.href = '/?paso=4';
    }
}

// Inicializar cuando el DOM esté listo
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        const paso3 = new Paso3Desglose();
        paso3.init();
    });
} else {
    const paso3 = new Paso3Desglose();
    paso3.init();
}

export default Paso3Desglose;
