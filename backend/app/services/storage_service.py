from functools import lru_cache
from pathlib import Path, PurePosixPath

import boto3

from app.core.config import settings


def get_local_path(storage_key: str) -> Path:
    """Gera um caminho local seguro para o arquivo."""

    key = PurePosixPath(storage_key)

    if key.is_absolute() or ".." in key.parts:
        raise ValueError("Caminho de armazenamento inválido.")

    backend_dir = Path(__file__).resolve().parents[2]
    storage_dir = Path(settings.upload_dir)

    if not storage_dir.is_absolute():
        storage_dir = backend_dir / storage_dir

    root = storage_dir.resolve()
    file_path = (root / Path(*key.parts)).resolve()

    file_path.relative_to(root)

    return file_path


@lru_cache
def get_r2_client():
    """Cria o cliente S3 compatível com Cloudflare R2."""

    required_settings = [
        settings.r2_endpoint_url,
        settings.r2_access_key_id,
        settings.r2_secret_access_key,
        settings.r2_bucket_name,
    ]

    if not all(required_settings):
        raise RuntimeError("As configurações do Cloudflare R2 estão incompletas.")

    return boto3.client(
        "s3",
        endpoint_url=settings.r2_endpoint_url,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
    )


def save_pdf(storage_key: str, content: bytes) -> None:
    """Armazena o PDF localmente ou no Cloudflare R2."""

    if settings.storage_backend == "local":
        file_path = get_local_path(storage_key)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

    elif settings.storage_backend == "r2":
        client = get_r2_client()

        client.put_object(
            Bucket=settings.r2_bucket_name,
            Key=storage_key,
            Body=content,
            ContentType="application/pdf",
        )

    else:
        raise RuntimeError("Backend de armazenamento desconhecido.")


def read_pdf(storage_key: str) -> bytes:
    """Recupera o conteúdo de um PDF armazenado."""

    if settings.storage_backend == "local":
        return get_local_path(storage_key).read_bytes()

    if settings.storage_backend == "r2":
        response = get_r2_client().get_object(
            Bucket=settings.r2_bucket_name,
            Key=storage_key,
        )
        return response["Body"].read()

    raise RuntimeError("Backend de armazenamento desconhecido.")


def delete_pdf(storage_key: str) -> None:
    """Remove um PDF do armazenamento."""

    if settings.storage_backend == "local":
        get_local_path(storage_key).unlink(missing_ok=True)

    elif settings.storage_backend == "r2":
        get_r2_client().delete_object(
            Bucket=settings.r2_bucket_name,
            Key=storage_key,
        )