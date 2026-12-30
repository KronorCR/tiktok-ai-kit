// Verificar estilos del hero
const hero = document.querySelector('.hero-inicio');
const title = document.querySelector('.hero-inicio__title');

console.log('=== ESTILOS DEL HERO ===');
if (hero) {
  const heroStyles = window.getComputedStyle(hero);
  console.log('hero height:', heroStyles.height);
  console.log('hero background:', heroStyles.background.substring(0, 100));
  console.log('hero border-radius:', heroStyles.borderRadius);
  console.log('hero position:', heroStyles.position);
}

if (title) {
  const titleStyles = window.getComputedStyle(title);
  console.log('title font-size:', titleStyles.fontSize);
  console.log('title color:', titleStyles.color);
  console.log('title font-weight:', titleStyles.fontWeight);
  console.log('title line-height:', titleStyles.lineHeight);
}

// Verificar si el CSS se cargó
const css = Array.from(document.styleSheets).find(s => s.href && s.href.includes('paso0-inicio.css'));
console.log('paso0-inicio.css cargado:', !!css);
if (css) {
  console.log('Reglas CSS:', css.cssRules.length);
}
