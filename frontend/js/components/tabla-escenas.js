/**
 * Componente TablaEscenas
 * Tabla editable para visualizar y modificar escenas/planos
 */

class TablaEscenas {
    constructor(escenas, onUpdate) {
        this.escenas = escenas || [];
        this.onUpdate = onUpdate;
        this.escenasEditadas = JSON.parse(JSON.stringify(escenas)); // deep copy
    }

    render() {
        const tabla = document.createElement('div');
        tabla.className = 'tabla-escenas-container';
        
        tabla.innerHTML = `
            <div class="tabla-escenas-wrapper">
                <table class="tabla-escenas">
                    <thead>
                        <tr>
                            <th class="col-orden">#</th>
                            <th class="col-tiempo">Tiempo</th>
                            <th class="col-duracion">Duración</th>
                            <th class="col-accion">Acción</th>
                            <th class="col-dialogos">Diálogos</th>
                            <th class="col-acciones">Acciones</th>
                        </tr>
                    </thead>
                    <tbody id="tablaEscenasBody">
                        <!-- Filas se insertan aquí -->
                    </tbody>
                </table>
            </div>
        `;

        this.element = tabla;
        this.renderizarFilas();
        return tabla;
    }

    renderizarFilas() {
        const tbody = this.element.querySelector('#tablaEscenasBody');
        tbody.innerHTML = '';

        this.escenasEditadas.forEach((escena, index) => {
            const fila = this.crearFila(escena, index);
            tbody.appendChild(fila);
        });
    }

    crearFila(escena, index) {
        const fila = document.createElement('tr');
        fila.dataset.index = index;
        fila.className = 'fila-escena';

        const orden = escena.orden || index + 1;
        const inicio = this.formatearTiempo(escena.inicio || 0);
        const fin = this.formatearTiempo(escena.fin || 0);
        const duracion = escena.duracion_s || 0;
        const accion = escena.accion || '';
        const dialogos = escena.dialogos || escena.lineas || [];

        fila.innerHTML = `
            <td class="col-orden">${orden}</td>
            <td class="col-tiempo">
                <span class="tiempo-rango">${inicio} - ${fin}</span>
            </td>
            <td class="col-duracion">
                <span class="duracion-valor">${duracion}s</span>
            </td>
            <td class="col-accion">
                <div class="accion-editable" 
                     contenteditable="true" 
                     data-placeholder="Describe qué ocurre en esta escena..."
                     data-index="${index}"
                     data-campo="accion">${this.escaparHTML(accion)}</div>
            </td>
            <td class="col-dialogos">
                ${this.renderizarDialogos(dialogos, index)}
            </td>
            <td class="col-acciones">
                <button class="btn-icono btn-agregar-dialogo" 
                        data-index="${index}"
                        title="Agregar diálogo">
                    💬
                </button>
            </td>
        `;

        this.attachEventListenersFila(fila, index);
        return fila;
    }

    renderizarDialogos(dialogos, escenaIndex) {
        if (!dialogos || dialogos.length === 0) {
            return '<div class="dialogos-vacio">Sin diálogos</div>';
        }

        return `
            <div class="dialogos-lista">
                ${dialogos.map((dialogo, dialogoIndex) => {
                    const personaje = dialogo.personaje || dialogo.hablante || 'Personaje';
                    const texto = dialogo.texto || dialogo.dialogo || '';
                    
                    return `
                        <div class="dialogo-item" data-dialogo-index="${dialogoIndex}">
                            <strong>${personaje}:</strong>
                            <span class="dialogo-texto-editable" 
                                  contenteditable="true"
                                  data-escena="${escenaIndex}"
                                  data-dialogo="${dialogoIndex}"
                                  data-campo="dialogo">${this.escaparHTML(texto)}</span>
                            <button class="btn-eliminar-dialogo" 
                                    data-escena="${escenaIndex}"
                                    data-dialogo="${dialogoIndex}"
                                    title="Eliminar diálogo">×</button>
                        </div>
                    `;
                }).join('')}
            </div>
        `;
    }

    attachEventListenersFila(fila, index) {
        // Edición de acción
        const accionEditable = fila.querySelector('[data-campo="accion"]');
        accionEditable.addEventListener('blur', (e) => {
            this.actualizarCampo(index, 'accion', e.target.textContent.trim());
        });

        // Prevenir enter key (que rompería el contenteditable)
        accionEditable.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                e.target.blur();
            }
        });

        // Edición de diálogos
        fila.querySelectorAll('[data-campo="dialogo"]').forEach(dialogoEl => {
            dialogoEl.addEventListener('blur', (e) => {
                const escenaIdx = parseInt(e.target.dataset.escena);
                const dialogoIdx = parseInt(e.target.dataset.dialogo);
                const nuevoTexto = e.target.textContent.trim();
                this.actualizarDialogo(escenaIdx, dialogoIdx, nuevoTexto);
            });

            dialogoEl.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    e.target.blur();
                }
            });
        });

        // Agregar diálogo
        const btnAgregar = fila.querySelector('.btn-agregar-dialogo');
        btnAgregar.addEventListener('click', () => {
            this.agregarDialogo(index);
        });

        // Eliminar diálogo
        fila.querySelectorAll('.btn-eliminar-dialogo').forEach(btn => {
            btn.addEventListener('click', () => {
                const escenaIdx = parseInt(btn.dataset.escena);
                const dialogoIdx = parseInt(btn.dataset.dialogo);
                this.eliminarDialogo(escenaIdx, dialogoIdx);
            });
        });
    }

    actualizarCampo(index, campo, valor) {
        this.escenasEditadas[index][campo] = valor;
        
        // Validar que acción no esté vacía
        if (campo === 'accion' && !valor) {
            this.marcarError(index, 'accion', 'La acción no puede estar vacía');
        } else {
            this.limpiarError(index, 'accion');
        }

        if (this.onUpdate) {
            this.onUpdate(this.escenasEditadas);
        }
    }

    actualizarDialogo(escenaIndex, dialogoIndex, nuevoTexto) {
        if (!this.escenasEditadas[escenaIndex].dialogos) {
            this.escenasEditadas[escenaIndex].dialogos = [];
        }

        if (this.escenasEditadas[escenaIndex].dialogos[dialogoIndex]) {
            this.escenasEditadas[escenaIndex].dialogos[dialogoIndex].texto = nuevoTexto;
        }

        if (this.onUpdate) {
            this.onUpdate(this.escenasEditadas);
        }
    }

    agregarDialogo(escenaIndex) {
        if (!this.escenasEditadas[escenaIndex].dialogos) {
            this.escenasEditadas[escenaIndex].dialogos = [];
        }

        const personaje = prompt('Nombre del personaje:');
        if (!personaje) return;

        const nuevoDialogo = {
            personaje: personaje,
            texto: 'Escribe el diálogo aquí...',
            tiempo: this.escenasEditadas[escenaIndex].inicio || 0
        };

        this.escenasEditadas[escenaIndex].dialogos.push(nuevoDialogo);
        
        // Re-renderizar solo esta fila
        const fila = this.element.querySelector(`tr[data-index="${escenaIndex}"]`);
        const nuevaFila = this.crearFila(this.escenasEditadas[escenaIndex], escenaIndex);
        fila.replaceWith(nuevaFila);

        if (this.onUpdate) {
            this.onUpdate(this.escenasEditadas);
        }
    }

    eliminarDialogo(escenaIndex, dialogoIndex) {
        if (!confirm('¿Eliminar este diálogo?')) return;

        this.escenasEditadas[escenaIndex].dialogos.splice(dialogoIndex, 1);
        
        // Re-renderizar solo esta fila
        const fila = this.element.querySelector(`tr[data-index="${escenaIndex}"]`);
        const nuevaFila = this.crearFila(this.escenasEditadas[escenaIndex], escenaIndex);
        fila.replaceWith(nuevaFila);

        if (this.onUpdate) {
            this.onUpdate(this.escenasEditadas);
        }
    }

    marcarError(index, campo, mensaje) {
        const fila = this.element.querySelector(`tr[data-index="${index}"]`);
        const elemento = fila.querySelector(`[data-campo="${campo}"]`);
        if (elemento) {
            elemento.classList.add('campo-error');
            elemento.title = mensaje;
        }
    }

    limpiarError(index, campo) {
        const fila = this.element.querySelector(`tr[data-index="${index}"]`);
        const elemento = fila.querySelector(`[data-campo="${campo}"]`);
        if (elemento) {
            elemento.classList.remove('campo-error');
            elemento.title = '';
        }
    }

    formatearTiempo(segundos) {
        const mins = Math.floor(segundos / 60);
        const secs = Math.floor(segundos % 60);
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    }

    escaparHTML(texto) {
        const div = document.createElement('div');
        div.textContent = texto;
        return div.innerHTML;
    }

    obtenerEscenasEditadas() {
        return this.escenasEditadas;
    }

    validar() {
        const errores = [];
        
        this.escenasEditadas.forEach((escena, index) => {
            if (!escena.accion || escena.accion.trim() === '') {
                errores.push(`Escena ${index + 1}: La acción no puede estar vacía`);
                this.marcarError(index, 'accion', 'Requerido');
            }
        });

        return {
            valido: errores.length === 0,
            errores
        };
    }
}

export default TablaEscenas;
