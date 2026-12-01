"""Storage abstraction — local filesystem, S3/MinIO compatible."""

from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.config import settings


class StorageBackend(ABC):
    @abstractmethod
    async def save(self, data: bytes, filename: str, subdir: str = "") -> str:
        ...

    @abstractmethod
    async def read(self, path: str) -> bytes | None:
        ...

    @abstractmethod
    async def delete(self, path: str) -> bool:
        ...

    @abstractmethod
    def url(self, path: str) -> str:
        ...


class LocalStorage(StorageBackend):
    def __init__(self, base_dir: str | Path | None = None) -> None:
        self.base_dir = Path(base_dir or settings.UPLOAD_DIR)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve(self, subdir: str, filename: str) -> Path:
        directory = self.base_dir / subdir if subdir else self.base_dir
        directory.mkdir(parents=True, exist_ok=True)
        return directory / filename

    async def save(self, data: bytes, filename: str, subdir: str = "") -> str:
        ext = os.path.splitext(filename)[1]
        unique_name = f"{uuid.uuid4()}{ext}"
        path = self._resolve(subdir, unique_name)
        with open(path, "wb") as f:
            f.write(data)
        return f"/uploads/{subdir}/{unique_name}" if subdir else f"/uploads/{unique_name}"

    async def read(self, path: str) -> bytes | None:
        full_path = self.base_dir / path.lstrip("/uploads/")
        if not full_path.exists():
            return None
        with open(full_path, "rb") as f:
            return f.read()

    async def delete(self, path: str) -> bool:
        full_path = self.base_dir / path.lstrip("/uploads/")
        if full_path.exists():
            full_path.unlink()
            return True
        return False

    def url(self, path: str) -> str:
        return path


try:
    import boto3
    from botocore.exceptions import ClientError

    class S3Storage(StorageBackend):
        def __init__(self) -> None:
            self.bucket = settings.S3_BUCKET
            self.client = boto3.client(
                "s3",
                endpoint_url=settings.S3_ENDPOINT or None,
                aws_access_key_id=settings.S3_ACCESS_KEY,
                aws_secret_access_key=settings.S3_SECRET_KEY,
                region_name=settings.S3_REGION,
            )
            self.client.head_bucket(Bucket=self.bucket)

        async def save(self, data: bytes, filename: str, subdir: str = "") -> str:
            ext = os.path.splitext(filename)[1]
            key = f"{subdir}/{uuid.uuid4()}{ext}" if subdir else f"{uuid.uuid4()}{ext}"
            self.client.put_object(Bucket=self.bucket, Key=key, Body=data)
            return f"/s3/{key}"

        async def read(self, path: str) -> bytes | None:
            key = path.lstrip("/s3/")
            try:
                obj = self.client.get_object(Bucket=self.bucket, Key=key)
                return obj["Body"].read()
            except ClientError:
                return None

        async def delete(self, path: str) -> bool:
            key = path.lstrip("/s3/")
            try:
                self.client.delete_object(Bucket=self.bucket, Key=key)
                return True
            except ClientError:
                return False

        def url(self, path: str) -> str:
            key = path.lstrip("/s3/")
            return f"{settings.S3_PUBLIC_URL}/{self.bucket}/{key}"

except ImportError:
    S3Storage = None  # type: ignore


class StorageFactory:
    _backend: StorageBackend | None = None

    @classmethod
    def get(cls) -> StorageBackend:
        if cls._backend is None:
            if settings.STORAGE_BACKEND == "s3" and S3Storage is not None:
                cls._backend = S3Storage()
                import logging
                logging.getLogger(__name__).info("Using S3 storage: %s", settings.S3_BUCKET)
            else:
                cls._backend = LocalStorage()
        return cls._backend


storage = StorageFactory.get()
