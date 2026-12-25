#!/bin/bash
# Script rápido para encontrar sesión con personajes melón

echo "========================================================================"
echo "BUSCANDO SESIONES CON IMÁGENES DE PERSONAJES"
echo "========================================================================"
echo ""

# Buscar todas las imágenes de personajes
echo "Buscando archivos personaje_*.jpg|png|webp..."
echo ""

find data/sessions -type f \( -name "personaje_*.jpg" -o -name "personaje_*.png" -o -name "personaje_*.webp" \) 2>/dev/null | while read -r img; do
    # Extraer session_id del path: data/sessions/SESSION_ID/...
    session_id=$(echo "$img" | cut -d'/' -f3)
    img_name=$(basename "$img")
    
    echo "✓ $session_id: $img_name"
done | sort -u

echo ""
echo "========================================================================"
echo "Session IDs con imágenes (últimos 10):"
echo "========================================================================"

# Listar directorios con imágenes, ordenados por fecha
ls -td data/sessions/*/ 2>/dev/null | head -10 | while read -r dir; do
    session_id=$(basename "$dir")
    num_imgs=$(find "$dir" -type f \( -name "personaje_*.jpg" -o -name "personaje_*.png" -o -name "personaje_*.webp" \) 2>/dev/null | wc -l)
    if [ "$num_imgs" -gt 0 ]; then
        echo "$session_id ($num_imgs imágenes de personajes)"
    fi
done
