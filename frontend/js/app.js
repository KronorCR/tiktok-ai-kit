// app.js - Inicialización
console.log('TikTok Historia Generator V2 - Loaded');

document.addEventListener('DOMContentLoaded', () => {
    const testBtn = document.getElementById('testApi');
    const responseEl = document.getElementById('apiResponse');
    
    if (testBtn) {
        testBtn.addEventListener('click', async () => {
            try {
                responseEl.textContent = 'Conectando...';
                const response = await fetch('/health');
                const data = await response.json();
                responseEl.textContent = JSON.stringify(data, null, 2);
            } catch (error) {
                console.error('Error:', error);
                responseEl.textContent = 'Error: ' + error.message;
            }
        });
    }
});
