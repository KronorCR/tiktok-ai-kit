"""
scripts/migrar_a_r2.py
Sube al bucket R2 todos los archivos locales de:
  - data/sessions/     -> sessions/
  - data/preprocessed/ -> preprocessed/
  - data/input_videos/ -> input_videos/

Uso:
    python scripts/migrar_a_r2.py              # migra todo
    python scripts/migrar_a_r2.py --dry-run    # muestra qué subiría, sin subir
    python scripts/migrar_a_r2.py --solo sessions  # solo sesiones
    python scripts/migrar_a_r2.py --solo preprocessed
    python scripts/migrar_a_r2.py --solo input_videos

Requiere las variables R2_* en el entorno o en un .env en la raíz del proyecto.
"""
from __future__ import annotations

import argparse
import mimetypes
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Cargar .env si existe
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
env_file = ROOT / ".env"
if env_file.is_file():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

sys.path.insert(0, str(ROOT / "src"))

# ---------------------------------------------------------------------------
# Verificar credenciales antes de importar storage
# ---------------------------------------------------------------------------
REQUIRED = ["R2_ENDPOINT", "R2_ACCESS_KEY", "R2_SECRET_KEY", "R2_BUCKET"]
missing = [v for v in REQUIRED if not os.getenv(v)]
if missing:
    print(f"ERROR: Faltan variables de entorno: {', '.join(missing)}")
    print("       Ponlas en .env o en el entorno antes de correr el script.")
    sys.exit(1)

import storage as s  # noqa: E402  (import después de setear env vars)

# ---------------------------------------------------------------------------
# Carpetas a migrar: (carpeta_local, prefijo_en_r2)
# ---------------------------------------------------------------------------
DATA_DIR = ROOT / "data"
CARPETAS = {
    "sessions":     (DATA_DIR / "sessions",     "sessions/"),
    "preprocessed": (DATA_DIR / "preprocessed", "preprocessed/"),
    "input_videos": (DATA_DIR / "input_videos", "input_videos/"),
}


def content_type(path: Path) -> str:
    ct, _ = mimetypes.guess_type(str(path))
    return ct or "application/octet-stream"


def migrar_carpeta(
    local_dir: Path,
    r2_prefix: str,
    dry_run: bool,
) -> tuple[int, int, int]:
    """Sube todos los archivos de local_dir a R2 bajo r2_prefix.
    Devuelve (subidos, ya_existian, errores).
    """
    if not local_dir.is_dir():
        print(f"  Carpeta no existe, se omite: {local_dir}")
        return 0, 0, 0

    archivos = [p for p in local_dir.rglob("*") if p.is_file()]
    subidos = ya = errores = 0

    for archivo in archivos:
        rel = archivo.relative_to(local_dir)
        key = r2_prefix + str(rel).replace("\\", "/")

        if dry_run:
            print(f"  [DRY] {archivo.name}  ->  {key}")
            subidos += 1
            continue

        try:
            if s.file_exists(key):
                ya += 1
                print(f"  = ya existe: {key}")
            else:
                data = archivo.read_bytes()
                s.write_file(key, data, content_type(archivo))
                subidos += 1
                print(f"  ↑ subido:    {key}  ({len(data):,} bytes)")
        except Exception as e:
            errores += 1
            print(f"  ✗ error:     {key}  ({e})")

    return subidos, ya, errores


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Migrar archivos locales a Cloudflare R2")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar sin subir")
    parser.add_argument(
        "--solo",
        choices=["sessions", "preprocessed", "input_videos"],
        help="Migrar solo una carpeta",
    )
    args = parser.parse_args()

    modo = "[DRY RUN]" if args.dry_run else ""
    print(f"\nMigración local -> R2  {modo}")
    print(f"Bucket: {os.getenv('R2_BUCKET')}")
    print("=" * 50)

    total_sub = total_ya = total_err = 0
    carpetas = {args.solo: CARPETAS[args.solo]} if args.solo else CARPETAS

    for nombre, (local_dir, prefix) in carpetas.items():
        print(f"\n📁 {nombre}  ({local_dir})")
        sub, ya, err = migrar_carpeta(local_dir, prefix, args.dry_run)
        total_sub += sub
        total_ya += ya
        total_err += err

    print("\n" + "=" * 50)
    if args.dry_run:
        print(f"  Archivos que se subirían: {total_sub}")
    else:
        print(f"  Subidos:      {total_sub}")
        print(f"  Ya existían:  {total_ya}")
        print(f"  Errores:      {total_err}")
    if total_err:
        print("  ⚠️  Algunos archivos fallaron. Vuelve a correr el script para reintentar.")
        sys.exit(1)
    else:
        print("  ✅ Migración completada sin errores.")


if __name__ == "__main__":
    main()
