# 🔍 Vista Previa: Comparación Baseline vs Enriquecido

## Ejemplo: Personaje P1 (Melona)

### ANTES (Baseline actual)
\\\json
{
  "id": "P1",
  "nombre": "Melona",
  "piel_o_superficie": "piel amarilla saturada lisa con rubor rosado tenue en mejillas",
  "cabeza": "rostro ovalado estilizado con dos mitades de melón anaranjado y hojas verdes",
  "ojos_y_cejas": "ojos grandes castaños oscuros, cejas negras arqueadas muy expresivas",
  "looks": [{
    "id": "L1",
    "prenda_superior": "buzo con cierre gris oscuro sobre cuello alto lila",
    "colores_y_materiales": "algodón mate gris carbón, punto lila, cuero sintético crema"
  }]
}
\\\

### DESPUÉS (Enriquecido esperado)
\\\json
{
  "id": "P1",
  "nombre": "Melona",
  "piel_o_superficie": "piel amarilla #FFD93D saturada con acabado liso mate (rugosidad 0.15), rubor rosado #FFB6C1 con opacidad 0.3 en mejillas",
  "cabeza": "rostro ovalado estilizado con dos mitades de melón anaranjado #FF8C42 de textura orgánica con vetas sutiles, hojas verdes #2D5016 con nervaduras visibles",
  "ojos_y_cejas": "ojos grandes castaños oscuros #3E2723 con brillo especular en iris superior, cejas negras #000000 arqueadas de grosor 4mm aprox.",
  "iluminacion_personaje": {
    "luz_clave": "3200K ámbar desde 45° izquierda-superior",
    "luz_relleno": "5000K neutra difusa desde derecha",
    "contraluz": "6500K fría desde ventana posterior"
  },
  "looks": [{
    "id": "L1",
    "prenda_superior": "buzo con cierre gris oscuro #3B3B3B de algodón felpa (280 g/m²) sobre cuello alto lila #C8A2D0 de tejido canalé",
    "colores_y_materiales": "algodón felpa mate gris carbón #3B3B3B con rugosidad 0.7, punto canalé lila #C8A2D0 con elasticidad visible, cuero sintético crema #F5E6D3 con textura granulada",
    "detalles_textura": {
      "buzo": "superficie felpa con micro-pelusas visibles, cierre metálico plateado #C0C0C0 con dientes individuales",
      "cuello": "nervaduras verticales de 2mm separación, tejido con ligero brillo satinado"
    }
  }]
}
\\\

---

## Ejemplo: Escenario E1 (Dormitorio lila de día)

### ANTES (Baseline actual)
\\\json
{
  "id": "E1",
  "nombre": "Dormitorio lila de día",
  "arquitectura_y_decorado": "paredes lila, cortinas moradas, cama con colcha acolchada, espejo de cuerpo entero con marco dorado",
  "paleta": "morado, lavanda, dorado, gris",
  "iluminacion": "luz natural cálida lateral desde ventana combinada con luz ambiental suave",
  "momento_del_dia": "mañana/tarde soleada"
}
\\\

### DESPUÉS (Enriquecido esperado)
\\\json
{
  "id": "E1",
  "nombre": "Dormitorio lila de día",
  "arquitectura_y_decorado": "paredes lila #D8BFD8 con acabado mate uniforme, cortinas moradas #8B4789 de tela translúcida tipo voile, cama con colcha acolchada patrón diamante 15x15cm en tono lavanda #E6E6FA, espejo de cuerpo entero 180x60cm aprox con marco dorado #D4AF37 de relieve barroco",
  "paleta": {
    "primario": "#D8BFD8 (paredes)",
    "secundario": "#8B4789 (cortinas)",
    "acento": "#D4AF37 (marco espejo)",
    "neutro": "#696969 (alfombra)"
  },
  "iluminacion": {
    "temperatura_global": "4500K luz día cálida",
    "luz_natural": "ventana lateral izquierda, ángulo 60° desde horizontal, intensidad alta con sombras suaves difusas",
    "luz_ambiental": "reflexión indirecta desde paredes lila, difusión uniforme sin fuentes visibles",
    "contraste": "ratio 3:1 entre zona iluminada (ventana) y sombra"
  },
  "momento_del_dia": "mañana/tarde soleada (10:00-14:00 aprox)",
  "objetos_medidos": {
    "espejo": "180x60cm marco dorado con ornamentos florales de 5cm relieve",
    "cama": "140x190cm colcha con patrón geométrico acolchado profundidad 3cm",
    "alfombra": "120x180cm textura de pelo corto 10mm grosor"
  }
}
\\\

---

## Mejoras Esperadas

| Aspecto | Antes | Después | Mejora |
|---------|-------|---------|--------|
| **Colores** | "amarilla saturada", "morado" | "#FFD93D", "#D8BFD8" | +100% (hex codes) |
| **Texturas** | "lisa", "mate" | "rugosidad 0.15", "felpa 280 g/m²" | +200% (parámetros) |
| **Iluminación** | "cálida lateral" | "4500K desde 60°, ratio 3:1" | +300% (técnico) |
| **Dimensiones** | "cama", "espejo" | "140x190cm", "180x60cm" | +∞ (antes: 0) |
| **Materiales** | "algodón mate" | "algodón felpa 280 g/m² rugosidad 0.7" | +250% (específico) |

---

**Estado:** ✅ Baseline guardada, ejemplos de mejora documentados
**Siguiente:** Implementar enriquecimiento automático con Gemini Vision
