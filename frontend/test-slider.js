import { SliderDuracion } from './components/slider-duracion.js';

// Test rápido
const container = document.createElement('div');
document.body.appendChild(container);

const slider = new SliderDuracion(container, 72, (val) => {
    console.log('onChange llamado:', val);
});

console.log('Slider creado:', slider);
console.log('Container:', slider.container);
console.log('Buscando #durationSlider:', slider.container.querySelector('#durationSlider'));
