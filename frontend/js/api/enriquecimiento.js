/**
 * Cliente API para enriquecimiento visual de ficha_maestra
 * 
 * Enriquece la ficha analizando frames del video con Gemini Vision
 * para agregar colores hex, texturas, iluminación y dimensiones precisas.
 */

const API_BASE = '/api';

/**
 * Enriquecer ficha_maestra con análisis visual (síncrono)
 * 
 * @param {string} sessionId - ID de la sesión
 * @param {Object} fichaMaestra - Ficha a enriquecer
 * @param {string} videoId - ID del video
 * @returns {Promise<{fichaEnriquecida: Object, stats: Object}>}
 */
export async function enriquecerFicha(sessionId, fichaMaestra, videoId) {
    const response = await fetch(`${API_BASE}/enriquecimiento/enriquecer-ficha`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            session_id: sessionId,
            ficha_maestra: fichaMaestra,
            video_id: videoId
        })
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al enriquecer ficha');
    }

    const data = await response.json();
    return {
        fichaEnriquecida: data.ficha_enriquecida,
        stats: data.stats
    };
}

/**
 * Enriquecer ficha con progreso en tiempo real via Server-Sent Events
 * 
 * @param {string} sessionId - ID de la sesión
 * @param {Object} fichaMaestra - Ficha a enriquecer
 * @param {string} videoId - ID del video
 * @param {Object} callbacks - Callbacks para eventos
 * @param {Function} callbacks.onProgress - Callback para progreso: (progreso, detalle) => void
 * @param {Function} callbacks.onComplete - Callback para completado: (fichaEnriquecida, stats) => void
 * @param {Function} callbacks.onError - Callback para error: (error) => void
 */
export function enriquecerFichaStream(sessionId, fichaMaestra, videoId, callbacks) {
    console.log('📡 [API] enriquecerFichaStream() iniciado');
    console.log('📡 [API] sessionId:', sessionId);
    console.log('📡 [API] videoId:', videoId);
    console.log('📡 [API] fichaMaestra keys:', Object.keys(fichaMaestra || {}));
    
    const requestBody = {
        session_id: sessionId,
        ficha_maestra: fichaMaestra,
        video_id: videoId
    };
    
    console.log('📡 [API] Request body size:', JSON.stringify(requestBody).length, 'bytes');
    console.log('📡 [API] Enviando POST a:', `${API_BASE}/enriquecimiento/enriquecer-ficha/stream`);
    
    // Enviar POST para iniciar el proceso SSE
    fetch(`${API_BASE}/enriquecimiento/enriquecer-ficha/stream`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestBody)
    }).then(response => {
        console.log('📡 [API] Response recibido:', response.status, response.statusText);
        console.log('📡 [API] Response headers:', [...response.headers.entries()]);
        
        if (!response.ok) {
            return response.text().then(errorText => {
                console.error('❌ [API] Error response body:', errorText);
                throw new Error(`Error ${response.status}: ${errorText}`);
            });
        }
        
        console.log('✅ [API] Response OK, iniciando lectura de stream...');
        
        // Leer stream de eventos SSE
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        
        console.log('📡 [API] Reader obtenido, iniciando processStream()');
        
        function processStream() {
            reader.read().then(({ done, value }) => {
                if (done) {
                    console.log('📡 [API] Stream terminado (done=true)');
                    return;
                }
                
                const chunk = decoder.decode(value, { stream: true });
                console.log('📡 [API] Chunk recibido:', chunk.length, 'bytes');
                console.log('📡 [API] Chunk content:', chunk.substring(0, 200)); // Primeros 200 chars
                
                buffer += chunk;
                
                // Procesar eventos completos (terminan con \n\n)
                const events = buffer.split('\n\n');
                buffer = events.pop() || ''; // Guardar evento incompleto
                
                console.log('📡 [API] Eventos completos en buffer:', events.length);
                
                events.forEach(eventStr => {
                    if (!eventStr.trim()) return;
                    
                    console.log('📡 [API] Procesando evento:', eventStr.substring(0, 100));
                    
                    const lines = eventStr.split('\n');
                    let eventType = 'message';
                    let eventData = '';
                    
                    lines.forEach(line => {
                        if (line.startsWith('event:')) {
                            eventType = line.substring(6).trim();
                        } else if (line.startsWith('data:')) {
                            eventData = line.substring(5).trim();
                        }
                    });
                    
                    if (!eventData) return;
                    
                    console.log('📡 [API] Evento tipo:', eventType, '- Data:', eventData.substring(0, 100));
                    
                    try {
                        const data = JSON.parse(eventData);
                        
                        console.log('✅ [API] Evento parseado:', eventType, data);
                        
                        switch (eventType) {
                            case 'progress':
                                if (callbacks.onProgress) {
                                    callbacks.onProgress(data.progreso, data.detalle);
                                }
                                break;
                            
                            case 'complete':
                                if (callbacks.onComplete) {
                                    callbacks.onComplete(data.ficha_enriquecida, data.stats);
                                }
                                break;
                            
                            case 'error':
                                if (callbacks.onError) {
                                    callbacks.onError(data.error);
                                }
                                break;
                        }
                    } catch (err) {
                        console.error('❌ [API] Error parseando evento SSE:', err);
                        console.error('❌ [API] Event data:', eventData);
                    }
                });
                
                // Continuar leyendo
                processStream();
            }).catch(err => {
                console.error('❌ [API] Error en reader.read():', err);
                if (callbacks.onError) {
                    callbacks.onError(err.message);
                }
            });
        }
        
        processStream();
        
    }).catch(err => {
        console.error('❌ [API] Error en fetch:', err);
        if (callbacks.onError) {
            callbacks.onError(err.message);
        }
    });
}

/**
 * Obtener estado del enriquecimiento de una sesión
 * 
 * @param {string} sessionId - ID de la sesión
 * @returns {Promise<{enriquecido: boolean, stats: Object|null}>}
 */
export async function getEnriquecimientoStatus(sessionId) {
    const response = await fetch(`${API_BASE}/enriquecimiento/status/${sessionId}`);

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error obteniendo status');
    }

    return await response.json();
}
