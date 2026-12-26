/**
 * API client para comunicación con backend FastAPI
 */

const API_BASE = '/api';

/**
 * Crear nueva sesión de proyecto
 * @param {Object} data - Datos iniciales del proyecto
 * @returns {Promise<Object>} Sesión creada
 */
export async function createSession(data = {}) {
  const response = await fetch(`${API_BASE}/session/create`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }
  
  return response.json();
}

/**
 * Obtener sesión por ID
 * @param {string} sessionId - ID de la sesión
 * @returns {Promise<Object>} Datos de la sesión
 */
export async function getSession(sessionId) {
  const response = await fetch(`${API_BASE}/session/${sessionId}`);
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }
  
  return response.json();
}

/**
 * Actualizar datos de sesión
 * @param {string} sessionId - ID de la sesión
 * @param {Object} updates - Campos a actualizar
 * @returns {Promise<Object>} Sesión actualizada
 */
export async function updateSession(sessionId, updates) {
  const response = await fetch(`${API_BASE}/session/update`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, updates })
  });
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }
  
  return response.json();
}

/**
 * Listar todas las sesiones
 * @returns {Promise<Array>} Lista de sesiones
 */
export async function listSessions() {
  const response = await fetch(`${API_BASE}/sessions/list`);
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }
  
  return response.json();
}

/**
 * Eliminar sesión
 * @param {string} sessionId - ID de la sesión
 * @returns {Promise<Object>} Confirmación de eliminación
 */
export async function deleteSession(sessionId) {
  const response = await fetch(`${API_BASE}/session/${sessionId}`, {
    method: 'DELETE'
  });
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }
  
  return response.json();
}
