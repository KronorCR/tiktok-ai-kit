/**
 * Gestión de estado local (sessionStorage)
 */

const STATE_KEY = 'tiktok_historia_state';

/**
 * Obtener estado actual
 * @returns {Object} Estado guardado o objeto vacío
 */
export function getState() {
  try {
    const stored = sessionStorage.getItem(STATE_KEY);
    return stored ? JSON.parse(stored) : {};
  } catch (err) {
    console.error('Error leyendo estado:', err);
    return {};
  }
}

/**
 * Guardar estado completo
 * @param {Object} state - Nuevo estado
 */
export function setState(state) {
  try {
    sessionStorage.setItem(STATE_KEY, JSON.stringify(state));
  } catch (err) {
    console.error('Error guardando estado:', err);
  }
}

/**
 * Actualizar campos específicos del estado
 * @param {Object} updates - Campos a actualizar
 */
export function updateState(updates) {
  const current = getState();
  setState({ ...current, ...updates });
}

/**
 * Limpiar estado
 */
export function clearState() {
  sessionStorage.removeItem(STATE_KEY);
}

/**
 * Obtener ID de sesión actual
 * @returns {string|null}
 */
export function getSessionId() {
  const state = getState();
  return state.sessionId || null;
}

/**
 * Guardar ID de sesión
 * @param {string} sessionId
 */
export function setSessionId(sessionId) {
  updateState({ sessionId });
}

/**
 * Obtener proyecto actual del estado
 * @returns {Object|null}
 */
export function getProject() {
  const state = getState();
  return state.proyecto || null;
}

/**
 * Guardar proyecto en estado local
 * @param {Object} proyecto
 */
export function setProject(proyecto) {
  updateState({ proyecto });
}
