/**
 * Validadores de pasos - Réplica de pipeline_utils.py::validar_paso_completo
 * Usados para habilitar/deshabilitar botones Continuar y mostrar tooltips
 */

import { getState } from './state.js';

/**
 * Verifica que un paso tiene todos los datos requeridos completos y válidos
 * @param {string} pasoId - ID del paso ('inicio', 'estilo', 'historia', etc.)
 * @returns {object} { valido: boolean, mensajeError: string|null }
 */
export function validarPasoCompleto(pasoId) {
  const proyecto = getProyectoActual();
  
  switch (pasoId) {
    case 'inicio':
      return validarPasoInicio(proyecto);
    
    case 'estilo':
      return validarPasoEstilo(proyecto);
    
    case 'historia':
      return validarPasoHistoria(proyecto);
    
    case 'desglose':
      return validarPasoDesglose(proyecto);
    
    case 'personajes':
      return validarPasoPersonajes(proyecto);
    
    case 'escenarios':
      return validarPasoEscenarios(proyecto);
    
    case 'animacion':
      return validarPasoAnimacion(proyecto);
    
    case 'titulo_portada':
      return validarPasoTituloPortada(proyecto);
    
    case 'publicacion':
      return { valido: true, mensajeError: null };
    
    default:
      return { valido: false, mensajeError: 'Paso no reconocido' };
  }
}

/**
 * Recolecta datos del proyecto actual desde sessionStorage
 */
function getProyectoActual() {
  const state = getState();
  const proyecto = state.proyecto || {};
  
  return {
    modo: proyecto.modo,
    video_referencia: proyecto.video_referencia,
    estilo_id: proyecto.estilo_id,
    estilo_custom_imagen: proyecto.estilo_custom_imagen,
    version_elegida: proyecto.version_elegida,
    breakdown: proyecto.breakdown,
    personajes_completos: proyecto.personajes_completos,
    escenarios: proyecto.escenarios,
    planos_con_prompts: proyecto.planos_con_prompts,
    titulo_elegido: proyecto.titulo_elegido,
  };
}

// Validadores individuales por paso

function validarPasoInicio(proyecto) {
  const modos = ['nueva', 'remake', 'segunda_parte'];
  
  if (!modos.includes(proyecto.modo)) {
    return { valido: false, mensajeError: 'Falta elegir modo (Nueva historia/Remake/Segunda parte)' };
  }
  
  if (proyecto.modo === 'remake' || proyecto.modo === 'segunda_parte') {
    if (!proyecto.video_referencia) {
      return { valido: false, mensajeError: 'Falta subir video de referencia' };
    }
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoEstilo(proyecto) {
  if (!proyecto.estilo_id) {
    return { valido: false, mensajeError: 'Falta elegir estilo visual' };
  }
  
  if (proyecto.estilo_id === 'estilo_propio') {
    if (!proyecto.estilo_custom_imagen) {
      return { valido: false, mensajeError: 'Falta subir imagen de referencia para estilo propio' };
    }
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoHistoria(proyecto) {
  const elegida = proyecto.version_elegida;
  
  if (!elegida || typeof elegida !== 'object') {
    return { valido: false, mensajeError: 'Falta elegir una versión de historia' };
  }
  
  if (!elegida.sinopsis || !elegida.titulo) {
    return { valido: false, mensajeError: 'La versión elegida está incompleta (falta sinopsis o título)' };
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoDesglose(proyecto) {
  const bd = proyecto.breakdown;
  
  if (!bd || typeof bd !== 'object') {
    return { valido: false, mensajeError: 'Falta generar el desglose de escenas' };
  }
  
  if (!bd.scenes || !Array.isArray(bd.scenes) || bd.scenes.length === 0) {
    return { valido: false, mensajeError: 'El desglose no tiene escenas' };
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoPersonajes(proyecto) {
  const pers = proyecto.personajes_completos;
  
  if (!Array.isArray(pers) || pers.length === 0) {
    return { valido: false, mensajeError: 'Falta generar personajes' };
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoEscenarios(proyecto) {
  const escs = proyecto.escenarios;
  
  if (!Array.isArray(escs) || escs.length === 0) {
    return { valido: false, mensajeError: 'Falta generar escenarios' };
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoAnimacion(proyecto) {
  const planos = proyecto.planos_con_prompts;
  
  if (!Array.isArray(planos) || planos.length === 0) {
    return { valido: false, mensajeError: 'Falta generar planos con prompts' };
  }
  
  return { valido: true, mensajeError: null };
}

function validarPasoTituloPortada(proyecto) {
  const titulo = String(proyecto.titulo_elegido || '').trim();
  
  if (!titulo) {
    return { valido: false, mensajeError: 'Falta elegir título' };
  }
  
  return { valido: true, mensajeError: null };
}