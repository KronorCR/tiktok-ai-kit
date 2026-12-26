/**
 * Slider de duración fluido con tira de película
 * Replicado de src/ui/pasos_inicio.py (HTML embebido en Streamlit)
 */

export class SliderDuracion {
    constructor(containerId, initialValue = 72, onChange) {
        this.container = document.getElementById(containerId);
        this.value = initialValue;
        this.onChange = onChange;
        this.isDragging = false;
        
        this.render();
        this.attachListeners();
    }
    
    render() {
        const html = `
            <div style="margin: 20px 0;">
                <div style="text-align: center; margin-bottom: 15px;">
                    <span style="font-size: 48px; font-weight: bold; color: #0068C9; font-family: monospace;" id="timeDisplay">
                        ${this.formatTime(this.value)}
                    </span>
                </div>
                
                <div style="position: relative; margin: 20px 0;">
                    <div style="height: 60px; background: linear-gradient(to right, #1f1f1f 0%, #1f1f1f 100%); border-radius: 8px; position: relative; overflow: hidden; box-shadow: inset 0 2px 8px rgba(0,0,0,0.3);">
                        <div style="position: absolute; top: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, #333 0px, #333 10px, transparent 10px, transparent 20px);"></div>
                        <div style="position: absolute; bottom: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, #333 0px, #333 10px, transparent 10px, transparent 20px);"></div>
                        <div id="filmProgress" style="position: absolute; top: 0; left: 0; height: 100%; background: linear-gradient(135deg, #0068C9 0%, #00A4E4 100%); width: ${this.getPercentage(this.value)}%; transition: width 0.05s linear; box-shadow: 2px 0 8px rgba(0, 104, 201, 0.5);"></div>
                    </div>
                </div>
                
                <input 
                    type="range" 
                    id="durationSlider" 
                    min="40" 
                    max="120" 
                    step="1" 
                    value="${this.value}"
                    style="width: 100%; height: 8px; -webkit-appearance: none; appearance: none; background: #e0e0e0; border-radius: 4px; outline: none; cursor: pointer;"
                >
                
                <div style="display: flex; justify-content: space-between; font-size: 14px; color: #666; margin-top: 8px;">
                    <span>Mínimo 0:40</span>
                    <span style="font-weight: 500;" id="currentLabel">Arrastra para ajustar</span>
                    <span>Máximo 2:00</span>
                </div>
                
                <div id="contextBox" style="background: #f0f2f6; border-radius: 8px; padding: 12px 16px; margin-top: 16px;">
                    <div style="display: flex; align-items: center; gap: 8px; margin: 4px 0; font-size: 14px; color: #262730;">
                        <span style="font-size: 16px;">🎯</span>
                        <span id="contextText" style="font-weight: 500;">${this.getContext(this.value)}</span>
                    </div>
                </div>
                
                <div id="suggestionBox" style="background: #E3F2FD; border-left: 4px solid #0068C9; padding: 12px 16px; margin-top: 12px; border-radius: 4px;">
                    <div style="font-size: 14px; color: #0068C9; font-weight: 500;" id="suggestionText">
                        ${this.getSuggestion(this.value)}
                    </div>
                </div>
                
                <style>
                    #durationSlider::-webkit-slider-thumb {
                        -webkit-appearance: none;
                        appearance: none;
                        width: 24px;
                        height: 24px;
                        background: #0068C9;
                        border: 3px solid white;
                        border-radius: 50%;
                        cursor: grab;
                        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
                        transition: transform 0.1s ease;
                    }
                    
                    #durationSlider:active::-webkit-slider-thumb {
                        cursor: grabbing;
                        transform: scale(1.2);
                    }
                    
                    #durationSlider::-moz-range-thumb {
                        width: 24px;
                        height: 24px;
                        background: #0068C9;
                        border: 3px solid white;
                        border-radius: 50%;
                        cursor: grab;
                        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
                    }
                </style>
            </div>
        `;
        
        this.container.innerHTML = html;
    }
    
    attachListeners() {
        const slider = document.getElementById('durationSlider');
        
        slider.addEventListener('mousedown', () => {
            this.isDragging = true;
        });
        
        slider.addEventListener('touchstart', () => {
            this.isDragging = true;
        });
        
        slider.addEventListener('input', (e) => {
            const value = parseInt(e.target.value);
            this.updateUI(value);
        });
        
        slider.addEventListener('mouseup', (e) => {
            if (this.isDragging) {
                this.isDragging = false;
                let finalValue = parseInt(e.target.value);
                
                // Redondear a múltiplo de 6
                finalValue = Math.round(finalValue / 6) * 6;
                
                slider.value = finalValue;
                this.value = finalValue;
                this.updateUI(finalValue);
                
                // Notificar cambio
                if (this.onChange) {
                    this.onChange(finalValue);
                }
            }
        });
        
        slider.addEventListener('touchend', () => {
            if (this.isDragging) {
                this.isDragging = false;
                let finalValue = parseInt(slider.value);
                finalValue = Math.round(finalValue / 6) * 6;
                slider.value = finalValue;
                this.value = finalValue;
                this.updateUI(finalValue);
                
                if (this.onChange) {
                    this.onChange(finalValue);
                }
            }
        });
    }
    
    updateUI(value) {
        document.getElementById('timeDisplay').textContent = this.formatTime(value);
        document.getElementById('filmProgress').style.width = this.getPercentage(value) + '%';
        document.getElementById('currentLabel').textContent = this.formatTime(value);
        document.getElementById('contextText').textContent = this.getContext(value);
        document.getElementById('suggestionText').textContent = this.getSuggestion(value);
    }
    
    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    }
    
    getPercentage(value) {
        return ((value - 40) / 80) * 100;
    }
    
    getContext(seconds) {
        if (seconds <= 50) {
            return 'Video corto, ideal para un único gancho directo';
        } else if (seconds <= 90) {
            return 'Duración clásica de TikTok, versátil y efectiva';
        } else {
            return 'Video largo, ideal para historias complejas o múltiples ganchos';
        }
    }
    
    getSuggestion(seconds) {
        const umbral = 72 * 1.15; // 83s
        const parts = seconds <= umbral ? 1 : 2;
        
        if (parts === 1) {
            return '💡 Sugerencia: 1 parte (video completo en un solo TikTok)';
        } else {
            return `💡 Sugerencia: ${parts} partes (dividir en mini-series)`;
        }
    }
    
    getValue() {
        return this.value;
    }
}
