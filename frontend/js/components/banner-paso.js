/**
 * Banner de Paso - Réplica exacta de ui/theme.py::banner_paso()
 */

const BANNERS_PASOS = {
  inicio: {
    numero: 0,
    icono: "🏠",
    titulo: "Inicio del proyecto",
    que_haces: "el modo de trabajo (nueva historia, remake o segunda parte) y el idioma y la duración.",
    que_obtienes: "un proyecto activo listo para elegir estilo visual."
  },
  estilo: {
    numero: 1,
    icono: "🎨",
    titulo: "Estilo visual",
    que_haces: "la familia visual del video, con vista previa y filtro.",
    que_obtienes: "un estilo fijado que guiará todos los prompts de imagen."
  },
  historia: {
    numero: 2,
    icono: "📖",
    titulo: "Historia",
    que_haces: "cómo generar la historia: Ollama gratis, Gemini preciso o escritura manual.",
    que_obtienes: "3 versiones de historia para elegir (o la tuya) con gancho, giro y final."
  },
  desglose: {
    numero: 3,
    icono: "🎬",
    titulo: "Desglose escena por escena",
    que_haces: "revisar y corregir el desglose: escenas, diálogos, hooks y duración.",
    que_obtienes: "la estructura completa del video validada, lista para fichar personajes."
  },
  personajes: {
    numero: 4,
    icono: "👤",
    titulo: "Personajes",
    que_haces: "revisar las fichas visuales: paleta, rasgos y prompt de cada personaje.",
    que_obtienes: "la biblia visual que mantiene a los personajes consistentes entre escenas."
  },
  escenarios: {
    numero: 5,
    icono: "🏞",
    titulo: "Escenarios",
    que_haces: "revisar los escenarios extraídos y sus prompts de imagen ensamblados.",
    que_obtienes: "prompts visuales por escenario, listos para generar imágenes."
  },
  animacion: {
    numero: 6,
    icono: "🎞",
    titulo: "Animación",
    que_haces: "revisar el storyboard de planos y sus prompts completos.",
    que_obtienes: "la lista de planos con prompts enriquecidos para animar o generar imágenes."
  },
  titulo_portada: {
    numero: 7,
    icono: "🏷",
    titulo: "Título y portada",
    que_haces: "elegir entre los títulos generados y la descripción de portada.",
    que_obtienes: "título, descripción y hashtags finales del video."
  },
  publicacion: {
    numero: 8,
    icono: "📦",
    titulo: "Publicación",
    que_haces: "revisar el kit completo antes de exportarlo.",
    que_obtienes: "el kit final (.zip): guion, personajes, escenarios, planos y metadata."
  }
};

export function renderBannerPaso(pasoId) {
  const cfg = BANNERS_PASOS[pasoId];
  
  if (!cfg) {
    return '';
  }
  
  const numero = cfg.numero + 1;
  const total = Object.keys(BANNERS_PASOS).length;
  const paso_txt = `Paso ${numero} de ${total}`;
  const titulo_txt = cfg.titulo;
  const haces_txt = cfg.que_haces;
  const obtienes_txt = cfg.que_obtienes;
  
  const svg_animado = `
    <svg class="k-banner__svg" width="24" height="24" viewBox="0 0 24 24" fill="none" 
         xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle class="k-banner__svg-orbit" cx="12" cy="12" r="9" 
              stroke="#A5B4FC" stroke-width="1.5" stroke-dasharray="14 6" stroke-linecap="round"/>
      <path d="M12 6.5L13.6 10.4L17.5 12L13.6 13.6L12 17.5L10.4 13.6L6.5 12L10.4 10.4L12 6.5Z" 
            fill="#A5B4FC" fill-opacity="0.9"/>
    </svg>
  `;
  
  return `
    <div class="k-banner">
      <div class="k-banner__icono" title="${cfg.icono}">${svg_animado}</div>
      <div style="flex:1;">
        <div class="k-banner__paso">${paso_txt}</div>
        <div class="k-banner__titulo">${titulo_txt}</div>
        <div class="k-banner__fila"><b>Aquí eliges:</b> ${haces_txt}</div>
        <div class="k-banner__fila"><b>Obtienes:</b> ${obtienes_txt}</div>
      </div>
    </div>
  `;
}
