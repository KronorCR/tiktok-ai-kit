"""
Test directo de extracción de frames
"""
import sys
from pathlib import Path

# Agregar src/ al path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from constants import get_input_videos_dir
from ui.pasos_inicio import obtener_o_extraer_frames

print("🧪 Test extracción de frames...\n")

# Buscar el video
video_name = "SaveTik.io_7721745372921531670.mp4"
video_path = get_input_videos_dir() / video_name

print(f"1. Buscando video: {video_path}")
if not video_path.exists():
    print(f"   ❌ Video no existe en {get_input_videos_dir()}")
    exit(1)

print(f"   ✅ Video encontrado: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.2f} MB)\n")

# Intentar extraer frames
print("2. Extrayendo frames con ffmpeg...")
try:
    frames = obtener_o_extraer_frames(video_path)
    
    if not frames:
        print("   ❌ La función retornó lista vacía")
        exit(1)
    
    print(f"   ✅ Extraídos {len(frames)} frames\n")
    
    # Mostrar primeros 3 frames
    print("3. Primeros 3 frames:")
    for i, fr in enumerate(frames[:3]):
        print(f"   Frame #{fr['index']:02d}: {fr['timestamp_fmt']} → {fr['path']}")
    
    print(f"\n✅ Test completado exitosamente!")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
