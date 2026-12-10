"""
src/storage.py -- Capa de almacenamiento dual: Cloudflare R2 o sistema local.

Usa boto3 (compatible S3) para R2. Sin firma manual -- boto3 la maneja.

Si R2_ENDPOINT, R2_ACCESS_KEY, R2_SECRET_KEY y R2_BUCKET están en el entorno,
todos los archivos van a R2. Si no, usa el filesystem local.

API pública:
    read_file(key)         -> bytes | None
    write_file(key, data)  -> None
    delete_file(key)       -> None
    file_exists(key)       -> bool
    list_files(prefix)     -> list[str]
    write_text(key, text)  -> None
    read_text(key)         -> str | None
    local_path(key)        -> Path | None
    is_cloud_mode()        -> bool

La "key" es un path relativo dentro del bucket / carpeta raíz, por ejemplo:
    "sessions/abc123.json"
    "preprocessed/run_id/frame_001.png"
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Union

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
_R2_ENDPOINT = os.getenv("R2_ENDPOINT", "").rstrip("/")
_R2_ACCESS_KEY = os.getenv("R2_ACCESS_KEY", "")
_R2_SECRET_KEY = os.getenv("R2_SECRET_KEY", "")
_R2_BUCKET = os.getenv("R2_BUCKET", "")
_USE_R2 = bool(_R2_ENDPOINT and _R2_ACCESS_KEY and _R2_SECRET_KEY and _R2_BUCKET)

_LOCAL_ROOT: Optional[Path] = None


def set_local_root(path: Union[str, Path]) -> None:
    global _LOCAL_ROOT
    _LOCAL_ROOT = Path(path)


def _get_local_root() -> Path:
    if _LOCAL_ROOT is not None:
        return _LOCAL_ROOT
    src_dir = Path(__file__).resolve().parent
    return src_dir.parent / "data"


# ---------------------------------------------------------------------------
# Cliente boto3 (singleton)
# ---------------------------------------------------------------------------
_s3_client = None


def _get_s3():
    global _s3_client
    if _s3_client is None:
        import boto3
        from botocore.config import Config
        _s3_client = boto3.client(
            "s3",
            endpoint_url=_R2_ENDPOINT,
            aws_access_key_id=_R2_ACCESS_KEY,
            aws_secret_access_key=_R2_SECRET_KEY,
            region_name="auto",
            config=Config(signature_version="s3v4"),
        )
    return _s3_client


# ---------------------------------------------------------------------------
# Operaciones R2
# ---------------------------------------------------------------------------
def _r2_put(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    _get_s3().put_object(
        Bucket=_R2_BUCKET,
        Key=key,
        Body=data,
        ContentType=content_type,
    )


def _r2_get(key: str) -> Optional[bytes]:
    from botocore.exceptions import ClientError
    try:
        resp = _get_s3().get_object(Bucket=_R2_BUCKET, Key=key)
        return resp["Body"].read()
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return None
        raise


def _r2_delete(key: str) -> None:
    _get_s3().delete_object(Bucket=_R2_BUCKET, Key=key)


def _r2_head(key: str) -> bool:
    from botocore.exceptions import ClientError
    try:
        _get_s3().head_object(Bucket=_R2_BUCKET, Key=key)
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404", "403"):
            return False
        raise


def _r2_list(prefix: str) -> list[str]:
    paginator = _get_s3().get_paginator("list_objects_v2")
    keys = []
    for page in paginator.paginate(Bucket=_R2_BUCKET, Prefix=prefix):
        for obj in page.get("Contents", []):
            keys.append(obj["Key"])
    return keys


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------
def read_file(key: str) -> Optional[bytes]:
    if _USE_R2:
        return _r2_get(key)
    path = _get_local_root() / key
    if not path.is_file():
        return None
    return path.read_bytes()


def write_file(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    if _USE_R2:
        _r2_put(key, data, content_type)
        return
    path = _get_local_root() / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def delete_file(key: str) -> None:
    if _USE_R2:
        _r2_delete(key)
        return
    path = _get_local_root() / key
    if path.is_file():
        path.unlink()


def file_exists(key: str) -> bool:
    if _USE_R2:
        return _r2_head(key)
    return (_get_local_root() / key).is_file()


def list_files(prefix: str = "") -> list[str]:
    if _USE_R2:
        return _r2_list(prefix)
    root = _get_local_root()
    base = root / prefix if prefix else root
    if not base.exists():
        return []
    return [
        str(p.relative_to(root)).replace("\\", "/")
        for p in base.rglob("*")
        if p.is_file()
    ]


def write_text(key: str, text: str, encoding: str = "utf-8") -> None:
    content_type = "application/json" if key.endswith(".json") else "text/plain"
    write_file(key, text.encode(encoding), content_type)


def read_text(key: str, encoding: str = "utf-8") -> Optional[str]:
    data = read_file(key)
    if data is None:
        return None
    return data.decode(encoding)


def local_path(key: str) -> Optional[Path]:
    """
    Devuelve el Path local (modo local) o descarga a un temp (modo R2).
    Útil para herramientas que necesitan rutas del filesystem (FFmpeg, etc.).
    """
    if not _USE_R2:
        return _get_local_root() / key
    import tempfile
    data = _r2_get(key)
    if data is None:
        return None
    suffix = Path(key).suffix
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(data)
    tmp.close()
    return Path(tmp.name)


def is_cloud_mode() -> bool:
    return _USE_R2
