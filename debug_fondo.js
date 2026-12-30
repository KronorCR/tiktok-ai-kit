// Debug: encontrar qué elemento tiene fondo blanco
const continuar = document.querySelector('.continuar-section');
const parent = continuar?.parentElement;

console.log('=== DEBUG FONDO BLANCO ===');
console.log('continuar-section background:', window.getComputedStyle(continuar).backgroundColor);
console.log('Parent element:', parent?.className || parent?.id);
console.log('Parent background:', window.getComputedStyle(parent).backgroundColor);

// Buscar todos los ancestros hasta encontrar el blanco
let current = continuar;
let level = 0;
while (current && level < 10) {
  const bg = window.getComputedStyle(current).backgroundColor;
  console.log(`Level ${level} [${current.className || current.id || current.tagName}]:`, bg);
  if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') {
    console.log('^ Este es el que tiene color de fondo');
  }
  current = current.parentElement;
  level++;
}
