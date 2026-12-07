# Prompt para Gemini — Extracción de guiones virales

## Cómo usarlo

1. Abre Gemini (gemini.google.com) con un modelo que soporte video (Gemini 1.5 Pro o superior)
2. Adjunta el video
3. Copia y pega el bloque de abajo tal cual
4. Repite con cada video
5. Junta todas las filas en un archivo CSV (ver instrucciones al final)

---

## PROMPT (copia desde aquí hasta "FIN DEL PROMPT")

Eres un experto en guiones virales de TikTok. Tu tarea es analizar este video y extraer sus datos para entrenar una IA generadora de guiones.

Responde ÚNICAMENTE con una sola línea en formato CSV. Sin encabezado. Sin explicaciones. Sin saltos de línea dentro de los campos. Usa comillas dobles en cualquier campo que contenga comas.

Las columnas, en este orden exacto, son:

titulo_original,idioma_origen,duracion_s,estilo,guion_completo,notas

Definición de cada columna:

- titulo_original: título descriptivo del video (el que aparece o uno que lo resume bien)
- idioma_origen: código del idioma hablado. Usa: es-419 (español latino), en-US (inglés), pt-BR (portugués), etc.
- duracion_s: duración total del video en segundos. Solo el número entero.
- estilo: clasifica el video en UNO de estos valores exactos (en mayúsculas): TUTORIAL, HISTORIA, LISTA, REACCION, DRAMA, EDUCATIVO, COMEDIA
- guion_completo: transcripción literal del audio completo, palabra por palabra, tal como se escucha. Incluye todos los diálogos y la voz en off.
- notas: escribe exactamente en este formato: hook:TIPO|tesis:UNA ORACIÓN|elemento_viral:UNA ORACIÓN
  - TIPO del hook es uno de: pregunta_retorica, dato_sorprendente, conflicto, promesa, demostracion
  - tesis: la idea central del video en una oración
  - elemento_viral: el giro, trampa o momento que hace que la gente lo comparta

Ejemplo de respuesta correcta (una sola línea):
"Esposa atrapa a la amante con pegamento en sus tacones rojos",es-419,95,DRAMA,"Mi esposo me engaña en mi propia casa. Muy bien, este pegamento ultra fuerte se va directo a mis tacones rojos...","hook:conflicto|tesis:Una esposa usa pegamento en sus tacones para atrapar a la amante de su esposo.|elemento_viral:La amante queda pegada a los tacones y grita por ayuda justo cuando la esposa regresa."

## FIN DEL PROMPT

---

## Cómo armar el archivo CSV final

1. Abre el Bloc de notas (Notepad)
2. En la primera línea escribe exactamente esto:
   titulo_original,idioma_origen,duracion_s,estilo,guion_completo,notas
3. Pega cada fila que te dio Gemini en las líneas siguientes (una fila por video)
4. Guarda el archivo con estos parámetros:
   - Nombre: plantilla_etiquetado.csv
   - Ubicación: C:\ProyectoTikTok\data\guiones_virales\
   - Codificación: UTF-8 (en Notepad: Archivo → Guardar como → Codificación: UTF-8)

---

## Cómo ingestar el CSV al sistema

Una vez guardado el archivo, abre PowerShell y corre:

    cd C:\ProyectoTikTok
    .\.venv\Scripts\python src\ingest_bd.py ingest --rebuild-chroma

O desde la UI de Streamlit: pestaña "Ingestar RAG" → subir el CSV → botón Ingestar.

---

## Notas importantes

- Mínimo recomendado: 5 videos del mismo estilo (ej. 5 DRAMA)
- Mientras más videos ingrestes, mejor será la calidad del guion generado
- Si un video no tiene audio claro, escribe en guion_completo lo que se entiende
- No importa el orden de los videos en el CSV
