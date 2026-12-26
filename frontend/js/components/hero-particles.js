/**
 * Hero Particles Canvas Animation
 * COPIA EXACTA de theme.py render_hero_inicio() líneas 831-877
 */

export class HeroParticles {
  constructor(heroElement) {
    this.hero = heroElement;
    this.canvas = null;
    this.ctx = null;
    this.particles = [];
    this.raf = null;
    this.w = 0;
    this.h = 0;
    
    this._init();
  }

  _init() {
    // Detectar prefers-reduced-motion
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    
    // Crear canvas
    this.canvas = document.createElement('canvas');
    this.canvas.id = 'hero-particles';
    this.canvas.setAttribute('aria-hidden', 'true');
    
    this.hero.appendChild(this.canvas);
    this.ctx = this.canvas.getContext('2d');
    
    // Setup mouse tracking para glow
    this.hero.addEventListener('pointermove', (e) => {
      const r = this.hero.getBoundingClientRect();
      this.hero.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      this.hero.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
    
    // Resize handler - esperar a que el DOM tenga dimensiones
    // Usar requestAnimationFrame para asegurar que el layout está listo
    requestAnimationFrame(() => {
      this._resize();
    });
    window.addEventListener('resize', () => this._resize());
    
    // Crear partículas (24 puntos - EXACTO de theme.py)
    this.particles = Array.from({ length: 24 }, () => ({
      x: Math.random() * (this.w || 800),
      y: Math.random() * (this.h || 186),
      vx: (Math.random() - 0.5) * 0.35,
      vy: (Math.random() - 0.5) * 0.25,
      r: 1 + Math.random() * 1.6,
      a: 0.25 + Math.random() * 0.45
    }));
    
    // Iniciar animación
    this._animate();
  }

  _resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    
    // Usar dimensiones del hero (parent), no del canvas
    // El canvas tiene position:absolute entonces clientWidth es 0
    const rect = this.hero.getBoundingClientRect();
    this.w = rect.width || this.hero.offsetWidth || 800;
    this.h = rect.height || this.hero.offsetHeight || 152;
    
    this.canvas.width = this.w * dpr;
    this.canvas.height = this.h * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    
    console.log(`Canvas resized to ${this.w}x${this.h} (physical: ${this.canvas.width}x${this.canvas.height})`);
  }

  _animate() {
    this.ctx.clearRect(0, 0, this.w, this.h);
    
    // Dibujar cada partícula (EXACTO de theme.py)
    for (let i = 0; i < this.particles.length; i++) {
      const p = this.particles[i];
      
      // Actualizar posición
      p.x += p.vx;
      p.y += p.vy;
      
      // Wrap around edges
      if (p.x < 0) p.x = this.w;
      if (p.x > this.w) p.x = 0;
      if (p.y < 0) p.y = this.h;
      if (p.y > this.h) p.y = 0;
      
      // Dibujar
      this.ctx.beginPath();
      this.ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      this.ctx.fillStyle = 'rgba(165, 180, 252, ' + p.a + ')';
      this.ctx.fill();
    }
    
    this.raf = requestAnimationFrame(() => this._animate());
  }

  destroy() {
    if (this.raf) {
      cancelAnimationFrame(this.raf);
      this.raf = null;
    }
    if (this.canvas && this.canvas.parentNode) {
      this.canvas.parentNode.removeChild(this.canvas);
    }
  }
}
