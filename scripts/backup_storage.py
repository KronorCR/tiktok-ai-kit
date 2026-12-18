#!/usr/bin/env python3
"""
Script para backup de archivos en Cloudflare R2.
Genera un manifest JSON con lista de archivos y sus metadatos.

NOTA: Este script NO descarga los archivos, solo genera un inventario.
Para backup completo, usar rclone o AWS CLI con sync a S3.

Uso:
    python scripts/backup_storage.py
    python scripts/backup_storage.py --download backups/files/
"""
import sys
import os
from pathlib import Path
from datetime import datetime, timezone
import json
import argparse

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def list_r2_files():
    """
    Lista todos los archivos en R2.
    
    Returns:
        Lista de dicts con metadata de cada archivo
    """
    try:
        import boto3
        from botocore.client import Config
    except ImportError:
        print("Error: boto3 no instalado. Ejecuta: pip install boto3")
        sys.exit(1)
    
    # Leer configuración
    endpoint = os.getenv("R2_ENDPOINT")
    access_key = os.getenv("R2_ACCESS_KEY")
    secret_key = os.getenv("R2_SECRET_KEY")
    bucket = os.getenv("R2_BUCKET")
    
    if not all([endpoint, access_key, secret_key, bucket]):
        print("Error: Variables R2_* no configuradas en .env")
        print("Necesario: R2_ENDPOINT, R2_ACCESS_KEY, R2_SECRET_KEY, R2_BUCKET")
        sys.exit(1)
    
    # Cliente S3 (R2 es compatible)
    s3 = boto3.client(
        's3',
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version='s3v4')
    )
    
    print(f"Listando archivos en bucket: {bucket}")
    
    files = []
    paginator = s3.get_paginator('list_objects_v2')
    
    for page in paginator.paginate(Bucket=bucket):
        if 'Contents' in page:
            for obj in page['Contents']:
                files.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat(),
                    'etag': obj['ETag'].strip('"')
                })
                print(f"  ✓ {obj['Key']} ({obj['Size'] / (1024*1024):.2f} MB)")
    
    return files


def generate_manifest(files, output_path: Path):
    """
    Genera un manifest JSON con lista de archivos.
    
    Args:
        files: Lista de archivos
        output_path: Ruta del manifest
    """
    manifest = {
        'backup_date': datetime.now(timezone.utc).isoformat() + 'Z',
        'total_files': len(files),
        'total_size_bytes': sum(f['size'] for f in files),
        'files': files
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
    
    total_mb = manifest['total_size_bytes'] / (1024 * 1024)
    
    print(f"\n✓ Manifest generado: {output_path}")
    print(f"  Archivos: {manifest['total_files']}")
    print(f"  Tamaño total: {total_mb:.2f} MB")


def download_files(files, download_dir: Path):
    """
    Descarga todos los archivos de R2 a un directorio local.
    
    Args:
        files: Lista de archivos del manifest
        download_dir: Directorio donde descargar
    """
    try:
        import boto3
        from botocore.client import Config
    except ImportError:
        print("Error: boto3 no instalado")
        sys.exit(1)
    
    endpoint = os.getenv("R2_ENDPOINT")
    access_key = os.getenv("R2_ACCESS_KEY")
    secret_key = os.getenv("R2_SECRET_KEY")
    bucket = os.getenv("R2_BUCKET")
    
    s3 = boto3.client(
        's3',
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version='s3v4')
    )
    
    download_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\nDescargando {len(files)} archivos a {download_dir}...")
    
    for i, file_info in enumerate(files, 1):
        key = file_info['key']
        local_path = download_dir / key
        
        # Crear subdirectorios si es necesario
        local_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"  [{i}/{len(files)}] {key}")
        
        try:
            s3.download_file(bucket, key, str(local_path))
            print(f"    ✓ Descargado")
        except Exception as e:
            print(f"    ✗ Error: {e}")
    
    print(f"\n✓ Descarga completada")


def main():
    parser = argparse.ArgumentParser(description="Backup de archivos en R2")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Ruta del manifest (default: backups/r2_manifest_YYYYMMDD.json)"
    )
    parser.add_argument(
        "--download",
        type=Path,
        default=None,
        help="Directorio para descargar archivos (opcional, puede tardar)"
    )
    
    args = parser.parse_args()
    
    # Crear directorio de backups
    backups_dir = Path(__file__).parent.parent / "backups"
    backups_dir.mkdir(exist_ok=True)
    
    # Generar nombre de archivo
    if args.output:
        output_path = args.output
    else:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        output_path = backups_dir / f"r2_manifest_{timestamp}.json"
    
    # Listar archivos en R2
    files = list_r2_files()
    
    if not files:
        print("\n⚠️  No hay archivos en R2")
        return
    
    # Generar manifest
    generate_manifest(files, output_path)
    
    # Descargar archivos si se solicita
    if args.download:
        print("\n⚠️  ADVERTENCIA: Descargar todos los archivos puede tardar mucho")
        print(f"    Total a descargar: {sum(f['size'] for f in files) / (1024*1024):.2f} MB")
        
        resp = input("\n¿Continuar con la descarga? (y/N): ")
        if resp.lower() == 'y':
            download_files(files, args.download)
        else:
            print("Descarga cancelada")


if __name__ == "__main__":
    main()
