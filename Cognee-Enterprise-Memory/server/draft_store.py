"""MinIO object stores — draft (pre-scan) and final (post-scan) buckets."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
from typing import Any, Literal

from .config import settings

logger = logging.getLogger(__name__)


class DraftStoreError(RuntimeError):
    """Raised when the draft store is enabled but a write/connection fails.

    Surfaced to the upload caller so a failed draft is a LOUD, actionable error
    — never a silently-recorded file with a NULL draft_uri that can never be
    policy-scanned (which would make the collection's PII/vector alerts silently
    disappear).
    """


StoreKind = Literal["draft", "final"]

_fs: Any = None
_fs_lock = asyncio.Lock()

_s3: Any = None
_s3_lock = asyncio.Lock()


def content_hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data or b"").hexdigest()[:32]


def _bucket_for(kind: StoreKind) -> str:
    return settings.final_minio_bucket if kind == "final" else settings.draft_minio_bucket


def _object_path(
    kind: StoreKind,
    tenant_id: str,
    collection: str,
    file_id: str,
    filename: str,
) -> str:
    safe_name = filename.replace("\\", "/").split("/")[-1]
    bucket = _bucket_for(kind)
    prefix = "final" if kind == "final" else "draft"
    return f"{bucket}/{prefix}/{tenant_id}/{collection}/{file_id}/{safe_name}"


def _uri_for_path(path: str) -> str:
    return f"s3://{path}"


async def _get_fs() -> Any | None:
    global _fs
    if not settings.draft_store_enabled:
        return None
    if _fs is not None:
        return _fs
    async with _fs_lock:
        if _fs is not None:
            return _fs
        try:
            import s3fs  # type: ignore[import-untyped]

            _fs = s3fs.S3FileSystem(
                key=settings.draft_minio_access_key,
                secret=settings.draft_minio_secret_key,
                client_kwargs={"endpoint_url": settings.draft_minio_endpoint},
            )
            for bucket in (settings.draft_minio_bucket, settings.final_minio_bucket):
                if not await asyncio.to_thread(_fs.exists, bucket):
                    await asyncio.to_thread(_fs.mkdir, bucket)
            logger.info(
                "object stores ready (draft=%s, final=%s)",
                settings.draft_minio_bucket,
                settings.final_minio_bucket,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "draft object store UNAVAILABLE (endpoint=%s): %s — uploads that "
                "require a draft will now FAIL loudly instead of silently "
                "recording unscannable files",
                settings.draft_minio_endpoint, exc,
            )
            _fs = None
    return _fs


async def put_object(
    kind: StoreKind,
    tenant_id: str,
    collection: str,
    filename: str,
    content: bytes,
) -> tuple[str | None, str]:
    """Write bytes to draft or final store. Returns ``(s3_uri, content_hash)``."""
    ch = content_hash_bytes(content)
    fs = await _get_fs()
    if fs is None:
        return None, ch
    file_id = secrets.token_hex(8)
    path = _object_path(kind, tenant_id, collection, file_id, filename)

    def _write() -> None:
        with fs.open(path, "wb") as fh:
            fh.write(content)

    try:
        await asyncio.to_thread(_write)
        return _uri_for_path(path), ch
    except Exception as exc:  # noqa: BLE001
        logger.error("%s store write FAILED for %s: %s", kind, filename, exc)
        return None, ch


async def put_draft(
    tenant_id: str,
    collection: str,
    filename: str,
    content: bytes,
) -> tuple[str | None, str]:
    return await put_object("draft", tenant_id, collection, filename, content)


async def put_final(
    tenant_id: str,
    collection: str,
    filename: str,
    content: bytes,
) -> tuple[str | None, str]:
    return await put_object("final", tenant_id, collection, filename, content)


async def read_uri(uri: str) -> bytes | None:
    if not uri or not uri.startswith("s3://"):
        return None
    fs = await _get_fs()
    if fs is None:
        return None
    path = uri.removeprefix("s3://")

    def _read() -> bytes:
        return fs.cat_file(path)

    try:
        return await asyncio.to_thread(_read)
    except Exception as exc:  # noqa: BLE001
        logger.debug("object read failed %s: %s", uri, exc)
        return None


async def read_draft(draft_uri: str) -> bytes | None:
    return await read_uri(draft_uri)


async def read_final(final_uri: str) -> bytes | None:
    return await read_uri(final_uri)


async def _get_s3_client() -> Any | None:
    """boto3 S3 client for MinIO-safe single-object deletes.

    ``s3fs.rm`` routes deletes through the bulk ``DeleteObjects`` API, which many
    MinIO builds reject with ``MissingContentMD5``. Single-object ``delete_object``
    (s3v4) avoids that — the same approach used by reset_clean.
    """
    global _s3
    if not settings.draft_store_enabled:
        return None
    if _s3 is not None:
        return _s3
    async with _s3_lock:
        if _s3 is not None:
            return _s3
        try:
            import boto3  # type: ignore[import-untyped]
            from botocore.client import Config  # type: ignore[import-untyped]

            _s3 = boto3.client(
                "s3",
                endpoint_url=settings.draft_minio_endpoint,
                aws_access_key_id=settings.draft_minio_access_key,
                aws_secret_access_key=settings.draft_minio_secret_key,
                config=Config(signature_version="s3v4"),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("boto3 S3 client unavailable (falling back to s3fs): %s", exc)
            _s3 = None
    return _s3


def _split_s3_uri(uri: str) -> tuple[str, str] | None:
    """``s3://bucket/key/parts`` -> ``(bucket, key)``."""
    if not uri or not uri.startswith("s3://"):
        return None
    rest = uri.removeprefix("s3://")
    bucket, _, key = rest.partition("/")
    if not bucket or not key:
        return None
    return bucket, key


async def delete_uris(uris: list[str]) -> None:
    """Delete objects by ``s3://`` uri. MinIO-safe (single-object delete) + logged."""
    targets = [t for t in (_split_s3_uri(u) for u in (uris or [])) if t]
    if not targets:
        return

    client = await _get_s3_client()
    if client is not None:
        def _rm_boto() -> None:
            for bucket, key in targets:
                try:
                    client.delete_object(Bucket=bucket, Key=key)
                    logger.info("deleted object s3://%s/%s", bucket, key)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("delete failed s3://%s/%s: %s", bucket, key, exc)

        await asyncio.to_thread(_rm_boto)
        return

    # Fallback: s3fs single-file delete (rm_file avoids bulk DeleteObjects when available)
    fs = await _get_fs()
    if fs is None:
        return

    def _rm_fs() -> None:
        for bucket, key in targets:
            p = f"{bucket}/{key}"
            try:
                if hasattr(fs, "rm_file"):
                    fs.rm_file(p)
                elif fs.exists(p):
                    fs.rm(p)
                logger.info("deleted object %s (s3fs)", p)
            except Exception as exc:  # noqa: BLE001
                logger.warning("delete failed %s (s3fs): %s", p, exc)

    await asyncio.to_thread(_rm_fs)


async def delete_drafts(uris: list[str]) -> None:
    await delete_uris(uris)
