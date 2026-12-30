"""Test rápido de extracción de frames con ffmpeg configurado"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from constants import FFMPEG_BIN, get_input_videos_dir
from pipeline_utils import obtener_o_extraer_frames

print(f"✅ FFMPEG_BIN configurado: {FFMPEG_BIN}")
print(f"✅ Verificando que existe: {Path(FFMPEG_BIN).exists()}\n")

video_name = "SaveTik.io_7721745372921531670.mp4"
video_path = get_input_videos_dir() / video_name

if not video_path.exists():
    print(f"❌ Video no encontrado: {video_path}")
    sys.exit(1)

print(f"📹 Video: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.2f} MB)")
print("🎞️  Extrayendo frames...\n")

try:
    frames = obtener_o_extraer_frames(video_path)
    
    if not frames:
        print("❌ No se extrajeron frames")
        sys.exit(1)
    
    print(f"✅ Extraídos {len(frames)} frames exitosamente!\n")
    print("Primeros 3 frames:")
    for fr in frames[:3]:
        print(f"  #{fr['index']:02d} → {fr['timestamp_fmt']} → {fr['path'].name}")
    
    print(f"\n✅ Test completado! La extracción funciona correctamente.")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
