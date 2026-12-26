/**
 * Componente Botón Continuar con validación y tooltip
 * Usado en navegación entre pasos
 */

import { validarPasoCompleto } from '../validators.js';

/**
 * Renderiza botón "Continuar" con validación automática
 * @param {Object} options
 * @param {string} options.pasoActualId - ID del paso actual ('inicio', 'estilo', etc.)
 * @param {number} options.pasoSiguienteNum - Número del paso siguiente (1, 2, 3, etc.)
 * @param {string} options.pasoSiguienteNombre - Nombre del paso siguiente para el label
 * @param {Function} options.onContinuar - Callback opcional antes de navegar
 * @returns {HTMLElement} - Sección completa con botón y mensajes
 */
export function crearBotonContinuar(options) {
  const {
    pasoActualId,
    pasoSiguienteNum,
    pasoSiguienteNombre,
    onContinuar = null
  } = options;

  const section = document.createElement('div');
  section.className = 'continuar-section';

  // Validar paso actual
  const { valido, mensajeError } = validarPasoCompleto(pasoActualId);

  // Mensaje de estado
  if (!valido) {
    const mensaje = document.createElement('div');
    mensaje.className = 'mensaje-advertencia';
    mensaje.innerHTML = mensajeError;
    section.appendChild(mensaje);
  } else {
    const mensaje = document.createElement('div');
    mensaje.className = 'mensaje-exito';
    mensaje.textContent = '✅ Todo listo para continuar';
    section.appendChild(mensaje);
  }

  // Botón Continuar
  const btnContinuar = document.createElement('button');
  btnContinuar.className = 'btn-continuar';
  btnContinuar.textContent = `Continuar a Paso ${pasoSiguienteNum}: ${pasoSiguienteNombre} ➡`;
  btnContinuar.disabled = !valido;
  
  // Tooltip cuando está deshabilitado
  if (!valido) {
    btnContinuar.title = mensajeError;
    btnContinuar.style.cursor = 'not-allowed';
  }

  btnContinuar.addEventListener('click', async () => {
    if (!valido) return; // Seguridad extra

    // Ejecutar callback pre-navegación si existe
    if (onContinuar) {
      await onContinuar();
    }

    // Navegar al paso siguiente
    window.mostrarPaso(pasoSiguienteNum);
  });

  section.appendChild(btnContinuar);

  return section;
}

/**
 * Renderiza botones de navegación anterior/siguiente
 * @param {Object} options
 * @param {number} options.pasoActual - Número del paso actual
 * @param {string} options.pasoActualId - ID del paso actual para validación
 * @param {boolean} options.mostrarAnterior - Mostrar botón "⬅ Anterior"
 * @param {boolean} options.mostrarSiguiente - Mostrar botón "Siguiente ➡"
 * @param {Function} options.onSiguiente - Callback opcional antes de avanzar
 * @returns {HTMLElement} - Sección con botones de navegación
 */
export function crearNavegacionPaso(options) {
  const {
    pasoActual,
    pasoActualId,
    mostrarAnterior = true,
    mostrarSiguiente = true,
    onSiguiente = null
  } = options;

  const section = document.createElement('div');
  section.className = 'navegacion-paso';

  // Botón Anterior
  if (mostrarAnterior && pasoActual > 0) {
    const btnAnterior = document.createElement('button');
    btnAnterior.className = 'btn-paso btn-anterior';
    btnAnterior.textContent = '⬅ Anterior';
    btnAnterior.addEventListener('click', () => {
      window.mostrarPaso(pasoActual - 1);
    });
    section.appendChild(btnAnterior);
  }

  // Botón Siguiente (con validación)
  if (mostrarSiguiente) {
    const { valido, mensajeError } = validarPasoCompleto(pasoActualId);

    const btnSiguiente = document.createElement('button');
    btnSiguiente.className = 'btn-paso btn-siguiente';
    btnSiguiente.textContent = 'Siguiente ➡';
    btnSiguiente.disabled = !valido;

    if (!valido) {
      btnSiguiente.title = mensajeError;
      btnSiguiente.style.cursor = 'not-allowed';
    }

    btnSiguiente.addEventListener('click', async () => {
      if (!valido) return;

      if (onSiguiente) {
        await onSiguiente();
      }

      window.mostrarPaso(pasoActual + 1);
    });

    section.appendChild(btnSiguiente);
  }

  return section;
}
