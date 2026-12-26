/**
 * Slider de duracion fluido con tira de pelicula
 */

export class SliderDuracion {
    constructor(containerOrId, initialValue = 72, onChange) {
        if (typeof containerOrId === 'string') {
            this.container = document.getElementById(containerOrId);
        } else {
            this.container = containerOrId;
        }
        
        if (!this.container) {
            throw new Error('SliderDuracion: container no encontrado');
        }
        
        this.value = initialValue;
        this.onChange = onChange;
        
        this.render();
        
        // Esperar a que el DOM se actualice antes de adjuntar listeners
        setTimeout(() => {
            this.attachListeners();
        }, 0);
    }
    
    render() {
        const mins = Math.floor(this.value / 60);
        const secs = this.value % 60;
        const timeStr = `${mins}:${secs < 10 ? '0' : ''}${secs}`;
        const percentage = ((this.value - 40) / 80) * 100;
        
        this.container.innerHTML = `
            <div style="text-align: center; margin-bottom: 15px;">
                <span style="font-size: 48px; font-weight: bold; color: #A5B4FC; font-family: monospace;" id="timeDisplay">
                    ${timeStr}
                </span>
            </div>
            
            <div style="position: relative; margin: 20px 0;">
                <div style="height: 60px; background: rgba(26, 34, 53, 0.8); border-radius: 8px; position: relative; overflow: hidden; box-shadow: inset 0 2px 8px rgba(0,0,0,0.3); border: 1px solid rgba(148, 163, 184, 0.14);">
                    <div style="position: absolute; top: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, rgba(148, 163, 184, 0.1) 0px, rgba(148, 163, 184, 0.1) 10px, transparent 10px, transparent 20px);"></div>
                    <div style="position: absolute; bottom: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, rgba(148, 163, 184, 0.1) 0px, rgba(148, 163, 184, 0.1) 10px, transparent 10px, transparent 20px);"></div>
                    <div id="filmProgress" style="position: absolute; top: 0; left: 0; height: 100%; background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%); width: ${percentage}%; transition: width 0.05s linear; box-shadow: 2px 0 8px rgba(79, 70, 229, 0.5);"></div>
                </div>
            </div>
            
            <input 
                type="range" 
                id="durationSlider" 
                min="40" 
                max="120" 
                step="1" 
                value="${this.value}"
                style="width: 100%; height: 8px; -webkit-appearance: none; appearance: none; background: rgba(148, 163, 184, 0.14); border-radius: 4px; outline: none; cursor: pointer;"
            >
            
            <div style="display: flex; justify-content: space-between; font-size: 14px; color: #8B9AB3; margin-top: 8px;">
                <span>Minimo 0:40</span>
                <span style="font-weight: 500;" id="currentLabel">Arrastra para ajustar</span>
                <span>Maximo 2:00</span>
            </div>
            
            <div style="background: rgba(26, 34, 53, 0.65); border: 1px solid rgba(148, 163, 184, 0.14); border-radius: 8px; padding: 12px 16px; margin-top: 16px;">
                <div style="display: flex; align-items: center; gap: 8px; font-size: 14px; color: #E2E8F0;">
                    <span style="font-size: 16px;">📊</span>
                    <span id="contextText" style="font-weight: 500;">${this.getContext(this.value)}</span>
                </div>
            </div>
            
            <div style="background: rgba(99, 102, 241, 0.12); border-left: 4px solid #6366F1; padding: 12px 16px; margin-top: 12px; border-radius: 8px; border: 1px solid rgba(99, 102, 241, 0.25);">
                <div style="font-size: 14px; color: #A5B4FC; font-weight: 500;" id="suggestionText">
                    ${this.getSuggestion(this.value)}
                </div>
            </div>
            
            <style>
                #durationSlider::-webkit-slider-thumb {
                    -webkit-appearance: none;
                    width: 24px;
                    height: 24px;
                    background: #6366F1;
                    border: 3px solid white;
                    border-radius: 50%;
                    cursor: grab;
                    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.4);
                }
                
                #durationSlider:active::-webkit-slider-thumb {
                    cursor: grabbing;
                    transform: scale(1.2);
                }
                
                #durationSlider::-moz-range-thumb {
                    width: 24px;
                    height: 24px;
                    background: #6366F1;
                    border: 3px solid white;
                    border-radius: 50%;
                    cursor: grab;
                    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.4);
                }
            </style>
        `;
    }
    
    attachListeners() {
        const slider = this.container.querySelector('#durationSlider');
        const timeDisplay = this.container.querySelector('#timeDisplay');
        const filmProgress = this.container.querySelector('#filmProgress');
        const currentLabel = this.container.querySelector('#currentLabel');
        const contextText = this.container.querySelector('#contextText');
        const suggestionText = this.container.querySelector('#suggestionText');
        
        if (!slider) {
            console.error('Slider no encontrado');
            return;
        }
        
        slider.addEventListener('input', (e) => {
            const value = parseInt(e.target.value);
            const mins = Math.floor(value / 60);
            const secs = value % 60;
            const timeStr = `${mins}:${secs < 10 ? '0' : ''}${secs}`;
            const percentage = ((value - 40) / 80) * 100;
            
            timeDisplay.textContent = timeStr;
            filmProgress.style.width = percentage + '%';
            currentLabel.textContent = timeStr;
            contextText.textContent = this.getContext(value);
            suggestionText.textContent = this.getSuggestion(value);
        });
        
        slider.addEventListener('change', (e) => {
            let finalValue = parseInt(e.target.value);
            finalValue = Math.round(finalValue / 6) * 6;
            slider.value = finalValue;
            this.value = finalValue;
            
            const mins = Math.floor(finalValue / 60);
            const secs = finalValue % 60;
            const timeStr = `${mins}:${secs < 10 ? '0' : ''}${secs}`;
            const percentage = ((finalValue - 40) / 80) * 100;
            
            timeDisplay.textContent = timeStr;
            filmProgress.style.width = percentage + '%';
            currentLabel.textContent = timeStr;
            contextText.textContent = this.getContext(finalValue);
            suggestionText.textContent = this.getSuggestion(finalValue);
            
            if (this.onChange) {
                this.onChange(finalValue);
            }
        });
    }
    
    getContext(seconds) {
        if (seconds <= 50) return 'Video corto, ideal para gancho directo';
        if (seconds <= 90) return 'Duracion clasica de TikTok, versatil y efectiva';
        return 'Video largo, ideal para historias complejas';
    }
    
    getSuggestion(seconds) {
        const parts = seconds <= 83 ? 1 : 2;
        if (parts === 1) {
            return '💡 Sugerencia: 1 parte (video completo en un solo TikTok)';
        } else {
            return `💡 Sugerencia: ${parts} partes (dividir en mini-series)`;
        }
    }
}