# Fixtures para Tests de Baseline

Este directorio contiene videos de ejemplo para ejecutar tests de regresión.

## Videos necesarios

Para ejecutar el baseline completo, necesitas estos videos:

### 1. `video_ejemplo_1.mp4` (caso_1_remake, caso_3_segunda_parte)
- **Duración:** 60-72 segundos
- **Contenido sugerido:** Historia simple con 2-3 personajes, conflicto claro
- **Calidad:** 720p mínimo, formato vertical 9:16 preferible

### 2. `video_ejemplo_2.mp4` (caso_4_remake_largo)
- **Duración:** 90 segundos
- **Contenido sugerido:** Historia más compleja con 3-4 personajes
- **Calidad:** 720p mínimo, formato vertical 9:16 preferible

## Cómo agregar videos

Puedes usar tus propios videos de prueba. Colócalos en este directorio con estos nombres:

```bash
tests/fixtures/
├── video_ejemplo_1.mp4
└── video_ejemplo_2.mp4
```

## Alternativa: Ejecutar sin videos

Si no tienes videos de prueba, puedes ejecutar solo los casos que no requieren video:

```bash
# Editar baseline_regression.py y comentar casos que requieren video
# (caso_1, caso_3, caso_4)
```

Los casos `caso_2_nueva_historia_pulpo` y `caso_5_nueva_historia_corta` no requieren video.

## Crear videos de prueba sintéticos

Si necesitas generar videos de prueba rápidamente:

```bash
# Con ffmpeg, crear video de prueba de 60s con color sólido
ffmpeg -f lavfi -i color=c=blue:s=1080x1920:d=60 -f lavfi -i anullsrc \
  -c:v libx264 -t 60 -pix_fmt yuv420p video_ejemplo_1.mp4

# Para el video largo (90s)
ffmpeg -f lavfi -i color=c=red:s=1080x1920:d=90 -f lavfi -i anullsrc \
  -c:v libx264 -t 90 -pix_fmt yuv420p video_ejemplo_2.mp4
```

**NOTA:** Videos sintéticos no probarán la extracción real de contenido, pero permiten ejecutar el flujo completo.
