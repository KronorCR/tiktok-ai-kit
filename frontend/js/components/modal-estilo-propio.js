/**
 * Componente ModalEstiloPropio
 * Modal para que el usuario cree su propio estilo personalizado
 */

class ModalEstiloPropio {
    constructor(onGuardar) {
        this.onGuardar = onGuardar;
        this.render();
    }

    render() {
        const modalHTML = `
            <div id="modalEstiloPropio" class="modal">
                <div class="modal-overlay"></div>
                <div class="modal-contenido">
                    <div class="modal-header">
                        <h2>Tu Propio Estilo</h2>
                        <button class="modal-cerrar" aria-label="Cerrar">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="formEstiloPropio">
                            <div class="form-grupo">
                                <label for="estiloNombre">Nombre del estilo *</label>
                                <input 
                                    type="text" 
                                    id="estiloNombre" 
                                    name="nombre"
                                    placeholder="Ej: Robots Futuristas"
                                    required
                                    maxlength="50"
                                />
                            </div>

                            <div class="form-grupo">
                                <label for="estiloDescripcion">Descripción breve *</label>
                                <textarea 
                                    id="estiloDescripcion" 
                                    name="descripcion"
                                    placeholder="Describe tu estilo en 1-2 oraciones"
                                    required
                                    maxlength="150"
                                    rows="2"
                                ></textarea>
                            </div>

                            <div class="form-grupo">
                                <label for="estiloPrompt">Detalles visuales *</label>
                                <textarea 
                                    id="estiloPrompt" 
                                    name="style_prompt"
                                    placeholder="Describe los elementos visuales: colores, ambientación, tipo de personajes..."
                                    required
                                    maxlength="300"
                                    rows="4"
                                ></textarea>
                                <small class="form-ayuda">
                                    Ejemplo: "Robots metálicos en ciudades futuristas, colores neón, tecnología avanzada"
                                </small>
                            </div>

                            <div class="form-grupo">
                                <label for="estiloEjemplos">Ejemplos de personajes (opcional)</label>
                                <input 
                                    type="text" 
                                    id="estiloEjemplos" 
                                    name="ejemplos"
                                    placeholder="Separa con comas: Robot detective, IA rebelde, Cyborg héroe"
                                    maxlength="200"
                                />
                            </div>

                            <div class="modal-footer">
                                <button type="button" class="btn btn-secundario" id="btnCancelar">
                                    Cancelar
                                </button>
                                <button type="submit" class="btn btn-primario">
                                    Guardar Estilo
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        `;

        // Agregar modal al DOM si no existe
        if (!document.getElementById('modalEstiloPropio')) {
            document.body.insertAdjacentHTML('beforeend', modalHTML);
        }

        this.modal = document.getElementById('modalEstiloPropio');
        this.form = document.getElementById('formEstiloPropio');
        
        this.attachEventListeners();
    }

    attachEventListeners() {
        // Cerrar modal
        this.modal.querySelector('.modal-cerrar').addEventListener('click', () => this.cerrar());
        this.modal.querySelector('#btnCancelar').addEventListener('click', () => this.cerrar());
        this.modal.querySelector('.modal-overlay').addEventListener('click', () => this.cerrar());

        // Enviar formulario
        this.form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.guardarEstilo();
        });
    }

    abrir() {
        this.modal.classList.add('activo');
        document.body.style.overflow = 'hidden'; // Prevenir scroll del body
        
        // Focus en primer campo
        setTimeout(() => {
            document.getElementById('estiloNombre').focus();
        }, 100);
    }

    cerrar() {
        this.modal.classList.remove('activo');
        document.body.style.overflow = '';
        this.form.reset();
    }

    guardarEstilo() {
        const formData = new FormData(this.form);
        
        const estiloPropio = {
            id: 'estilo_personalizado_' + Date.now(),
            nombre: formData.get('nombre'),
            descripcion: formData.get('descripcion'),
            style_prompt: formData.get('style_prompt'),
            categoria: 'Personalizado',
            ejemplos: formData.get('ejemplos') 
                ? formData.get('ejemplos').split(',').map(e => e.trim()).filter(e => e)
                : [],
            es_personalizado: true
        };

        // Callback con el estilo creado
        if (this.onGuardar) {
            this.onGuardar(estiloPropio);
        }

        this.cerrar();
    }
}

export default ModalEstiloPropio;
