"""
Verbose Result Storage - MinIO client for storing large/streamed agent outputs.

When an agent's response is collected as a stream by the Integration Hub
(verbose Mode A), the full content is uploaded to MinIO and a presigned GET URL
is returned to the UI so the heavy payload never travels inline through the SSE
stream. The UI receives only a ``verbose`` flag plus the URL and fetches the
content on demand.

This client is used ONLY for Mode A (IH stream-collect). Mode B (agent
self-upload) needs no storage here because the agent already produced the URL.

Design notes:
- Uses the official ``minio`` Python SDK (no boto3 / AWS S3).
- All operations are best-effort: any failure is logged and ``None`` is
  returned so verbose storage can never break a running step.
- Blocking SDK calls are offloaded to the default executor to keep the event
  loop responsive (mirrors the HTTP-agent call pattern in ``activity.py``).
"""

import asyncio
import io
import logging
import os
import uuid
from datetime import timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse a boolean environment variable."""
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _ext_for_content_type(content_type: Optional[str]) -> str:
    """Map a response content-type to a file extension for the object key."""
    if not content_type:
        return ".bin"
    ct = content_type.lower().split(";")[0].strip()
    mapping = {
        "text/event-stream": ".txt",
        "application/x-ndjson": ".ndjson",
        "application/stream+json": ".ndjson",
        "application/json": ".json",
        "text/markdown": ".md",
        "text/plain": ".txt",
        "text/html": ".html",
    }
    return mapping.get(ct, ".bin")


def _sanitize(segment: Any) -> str:
    """Sanitize a path segment for use in an object key."""
    cleaned = "".join(
        c for c in str(segment) if c.isalnum() or c in ("-", "_", ".")
    )
    return cleaned or "x"


# Default verbose size threshold: 100 KB
_DEFAULT_VERBOSE_THRESHOLD_BYTES = 1000 * 1024


class VerboseStorageClient:
    """MinIO-backed store for verbose (stream-collected) agent responses.

    Verbose storage is enabled dynamically: if the agent response payload
    exceeds ``VERBOSE_SIZE_THRESHOLD_KB`` (default 100 KB) the content is
    uploaded to MinIO and a presigned URL is returned instead of inlining
    the heavy payload.  There is no separate on/off switch — MinIO
    credentials being present is sufficient to activate the feature.
    """

    def __init__(self) -> None:
        self.endpoint = os.getenv("MINIO_ENDPOINT", "")
        self.bucket = os.getenv("MINIO_BUCKET", "verbose-results")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "")
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "")
        self.secure = _env_bool("MINIO_SECURE", False)
        # Public endpoint used ONLY to generate presigned GET URLs. Uploads and
        # bucket operations always go through the internal ``MINIO_ENDPOINT``,
        # but the presigned URL handed to the UI/browser must point at a host
        # reachable from outside the cluster. Because the endpoint host is part
        # of the SigV4 signature, the URL is signed against this public host via
        # a dedicated presign client (see ``_get_presign_client``). Falls back
        # to the internal endpoint when unset.
        self.public_endpoint = os.getenv("MINIO_PUBLIC_ENDPOINT", "")
        self.public_secure = _env_bool("MINIO_PUBLIC_SECURE", self.secure)
        try:
            self.expiry = int(os.getenv("VERBOSE_PRESIGN_EXPIRY", "3600"))
        except (TypeError, ValueError):
            self.expiry = 3600
        try:
            self.size_threshold = (
                int(os.getenv("VERBOSE_SIZE_THRESHOLD_KB", "100")) * 1024
            )
        except (TypeError, ValueError):
            self.size_threshold = _DEFAULT_VERBOSE_THRESHOLD_BYTES

        self._client = None
        self._presign_client = None
        self._bucket_ready = False

    def is_configured(self) -> bool:
        """Return True if MinIO credentials are present (verbose storage ready)."""
        return bool(self.endpoint and self.access_key and self.secret_key)

    def exceeds_threshold(self, content: bytes) -> bool:
        """Return True if ``content`` is large enough to warrant verbose storage."""
        return len(content) >= self.size_threshold

    def _get_client(self):
        """Lazily build the MinIO client (import deferred so the dependency is
        only required when verbose storage is actually used)."""
        if self._client is None:
            from minio import Minio

            self._client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure,
            )
        return self._client

    def _get_presign_client(self):
        """Client used ONLY to generate presigned GET URLs.

        When ``MINIO_PUBLIC_ENDPOINT`` is set, presigning is performed against
        the public host so the returned URL is reachable by external clients
        (uploads still flow through the internal endpoint). Presigning is a
        pure local signing operation (no network call), so this client never
        needs to reach the public host. Falls back to the internal client when
        no public endpoint is configured."""
        if not self.public_endpoint:
            return self._get_client()
        if self._presign_client is None:
            from minio import Minio

            self._presign_client = Minio(
                self.public_endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.public_secure,
            )
        return self._presign_client

    def _ensure_bucket(self, client) -> None:
        if self._bucket_ready:
            return
        if not client.bucket_exists(self.bucket):
            client.make_bucket(self.bucket)
        self._bucket_ready = True

    def _upload_sync(
        self, object_key: str, content: bytes, content_type: Optional[str]
    ) -> str:
        """Blocking upload + presign. Runs in an executor thread."""
        client = self._get_client()
        self._ensure_bucket(client)
        client.put_object(
            self.bucket,
            object_key,
            io.BytesIO(content),
            length=len(content),
            content_type=content_type or "application/octet-stream",
        )
        # Sign the GET URL against the public endpoint (when configured) so the
        # UI/browser can fetch the object from outside the cluster.
        presign_client = self._get_presign_client()
        return presign_client.presigned_get_object(
            self.bucket,
            object_key,
            expires=timedelta(seconds=self.expiry),
        )

    async def upload_and_presign(
        self,
        tenant_id: str,
        execution_id: str,
        step_id: str,
        content: bytes,
        content_type: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        """Upload ``content`` to MinIO and return a presigned-URL descriptor.

        Returns ``None`` (never raises) when storage is disabled/unconfigured,
        the content is empty, or the upload fails for any reason.
        """
        if not self.is_configured():
            logger.info(
                "[VERBOSE] Storage not configured/enabled; skipping upload"
            )
            return None
        if not content:
            logger.info("[VERBOSE] Empty content; skipping upload")
            return None

        ext = _ext_for_content_type(content_type)
        object_key = (
            f"verbose/{_sanitize(tenant_id)}/{_sanitize(execution_id)}/"
            f"{_sanitize(step_id)}-{uuid.uuid4().hex[:8]}{ext}"
        )

        try:
            loop = asyncio.get_event_loop()
            url = await loop.run_in_executor(
                None,
                lambda: self._upload_sync(object_key, content, content_type),
            )
        except Exception as e:  # noqa: BLE001 - storage must never break a step
            logger.error(
                f"[VERBOSE] Upload failed: {e.__class__.__name__}: {str(e)[:200]}",
                exc_info=True,
            )
            return None

        logger.info(
            f"[VERBOSE] Stored {len(content)} bytes at "
            f"{self.bucket}/{object_key} (expires in {self.expiry}s)"
        )
        return {
            "object_key": object_key,
            "url": url,
            "expires_in": self.expiry,
            "content_type": content_type or "application/octet-stream",
            "size": len(content),
        }


_singleton: Optional[VerboseStorageClient] = None


def get_verbose_storage() -> VerboseStorageClient:
    """Return the process-wide verbose storage client singleton."""
    global _singleton
    if _singleton is None:
        _singleton = VerboseStorageClient()
    return _singleton
