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

// ========================================
// Endpoints de Historia (LLM)
// ========================================

/**
 * Generar 3 ideas de premisas
 * @param {string} estiloNombre - Nombre del estilo elegido
 * @returns {Promise<Object>} { ideas: [str, str, str] }
 */
export async function generarIdeas(estiloNombre) {
  const response = await fetch(`${API_BASE}/historia/generar-ideas`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ estilo_nombre: estiloNombre })
  });
  
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`HTTP ${response.status}: ${error}`);
  }
  
  return response.json();
}

/**
 * Expandir idea simple a ficha completa
 * @param {string} idea - Idea/premisa elegida
 * @param {Object} estiloData - Datos del estilo (opcional)
 * @param {number} duracionS - Duración en segundos
 * @returns {Promise<Object>} { ficha: {...} }
 */
export async function expandirIdea(idea, estiloData = null, duracionS = 72) {
  const response = await fetch(`${API_BASE}/historia/expandir-idea`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      idea, 
      estilo_data: estiloData,
      duracion_s: duracionS
    })
  });
  
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`HTTP ${response.status}: ${error}`);
  }
  
  return response.json();
}

/**
 * Generar 3 versiones de historia
 * @param {Object} ficha - Ficha completa del paso anterior
 * @param {Object} estiloData - Datos del estilo (opcional)
 * @param {string} modo - Modo ('nueva_historia', 'remake', 'segunda_parte')
 * @returns {Promise<Object>} { versiones: [{...}, {...}, {...}] }
 */
export async function generarVersiones(ficha, estiloData = null, modo = 'nueva_historia') {
  const response = await fetch(`${API_BASE}/historia/generar-versiones`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      ficha,
      estilo_data: estiloData,
      modo
    })
  });
  
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`HTTP ${response.status}: ${error}`);
  }
  
  return response.json();
}

/**
 * Generar fichas completas de personajes (Paso 4)
 * @param {Object} desglose - Desglose con characters
 * @param {Object} versionElegida - Versión elegida en Paso 2
 * @param {Object} estiloData - Datos del estilo
 * @returns {Promise<Object>} { personajes: [{...}, {...}] }
 */
export async function generarPersonajes(desglose, versionElegida, estiloData) {
  const response = await fetch(`${API_BASE}/historia/generar-personajes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      desglose,
      version_elegida: versionElegida,
      estilo_data: estiloData
    })
  });
  
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`HTTP ${response.status}: ${error}`);
  }
  
  return response.json();
}
