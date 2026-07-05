"""MinIO object stores — draft (pre-scan) and final (post-scan) buckets."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
from typing import Any, Literal

from .config import settings

logger = logging.getLogger(__name__)

StoreKind = Literal["draft", "final"]

_fs: Any = None
_fs_lock = asyncio.Lock()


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
            logger.warning("object store unavailable: %s — scanning in-memory only", exc)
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
        logger.warning("%s write failed for %s: %s", kind, filename, exc)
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


async def delete_uris(uris: list[str]) -> None:
    fs = await _get_fs()
    if fs is None or not uris:
        return
    paths = [u.removeprefix("s3://") for u in uris if u and u.startswith("s3://")]
    if not paths:
        return

    def _rm() -> None:
        for p in paths:
            try:
                if fs.exists(p):
                    fs.rm(p)
            except Exception:
                pass

    await asyncio.to_thread(_rm)


async def delete_drafts(uris: list[str]) -> None:
    await delete_uris(uris)
