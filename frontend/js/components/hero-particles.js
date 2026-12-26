/**
 * Hero Particles Canvas Animation
 * Replica el canvas de partículas de theme.py render_hero_inicio()
 * 24 puntos flotantes con movimiento suave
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
    // Crear canvas
    this.canvas = document.createElement('canvas');
    this.canvas.id = 'hero-particles';
    this.canvas.style.position = 'absolute';
    this.canvas.style.inset = '0';
    this.canvas.style.width = '100%';
    this.canvas.style.height = '100%';
    this.canvas.style.pointerEvents = 'none';
    this.canvas.setAttribute('aria-hidden', 'true');
    
    this.hero.appendChild(this.canvas);
    this.ctx = this.canvas.getContext('2d');
    
    // Resize
    this._resize();
    window.addEventListener('resize', () => this._resize());
    
    // Crear partículas (24 puntos)
    this._createParticles();
    
    // Mouse tracking para glow
    this._setupMouseTracking();
    
    // Iniciar animación
    this._animate();
  }

  _resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.w = this.canvas.clientWidth;
    this.h = this.canvas.clientHeight;
    this.canvas.width = this.w * dpr;
    this.canvas.height = this.h * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  _createParticles() {
    this.particles = Array.from({ length: 24 }, () => ({
      x: Math.random() * (this.w || 800),
      y: Math.random() * (this.h || 160),
      vx: (Math.random() - 0.5) * 0.35,
      vy: (Math.random() - 0.5) * 0.25,
      r: 1 + Math.random() * 1.6,
      a: 0.25 + Math.random() * 0.45
    }));
  }

  _setupMouseTracking() {
    // Glow que sigue el mouse (CSS vars --mx, --my)
    this.hero.addEventListener('pointermove', (e) => {
      const rect = this.hero.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      this.hero.style.setProperty('--mx', `${mx}px`);
      this.hero.style.setProperty('--my', `${my}px`);
    });
  }

  _animate() {
    if (!this.ctx) return;
    
    this.ctx.clearRect(0, 0, this.w, this.h);
    
    // Dibujar cada partícula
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
      this.ctx.fillStyle = `rgba(165, 180, 252, ${p.a})`;
      this.ctx.fill();
    }
    
    this.raf = requestAnimationFrame(() => this._animate());
  }

  destroy() {
    if (this.raf) {
      cancelAnimationFrame(this.raf);
    }
    if (this.canvas && this.canvas.parentNode) {
      this.canvas.parentNode.removeChild(this.canvas);
    }
  }
}
