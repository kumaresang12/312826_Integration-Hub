"""Create the Cognee raw-file bucket on the local MinIO instance (idempotent).

Usage (after cognee-raw-minio is healthy)::

    python scripts/ensure_cognee_minio_bucket.py

Env (defaults match docker-compose.cognee-infra.yml + upstream .env)::

    COGNEE_MINIO_ENDPOINT   http://localhost:9020
    COGNEE_MINIO_ACCESS_KEY minioadmin
    COGNEE_MINIO_SECRET_KEY minioadmin
    COGNEE_MINIO_BUCKET     cognee-raw
"""

from __future__ import annotations

import os
import sys


def main() -> int:
    endpoint = os.environ.get("COGNEE_MINIO_ENDPOINT", "http://localhost:9020")
    access_key = os.environ.get("COGNEE_MINIO_ACCESS_KEY", "minioadmin")
    secret_key = os.environ.get("COGNEE_MINIO_SECRET_KEY", "minioadmin")
    bucket = os.environ.get("COGNEE_MINIO_BUCKET", "cognee-raw")

    try:
        import s3fs
    except ImportError:
        print(
            "[ensure_cognee_minio_bucket] s3fs not installed — run: "
            "pip install 's3fs>=2024.2.0'",
            file=sys.stderr,
        )
        return 1

    fs = s3fs.S3FileSystem(
        key=access_key,
        secret=secret_key,
        client_kwargs={"endpoint_url": endpoint},
    )

    try:
        if fs.exists(bucket):
            print(f"[ensure_cognee_minio_bucket] bucket {bucket!r} already exists at {endpoint}")
            return 0
        fs.mkdir(bucket)
        print(f"[ensure_cognee_minio_bucket] created bucket {bucket!r} at {endpoint}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(
            f"[ensure_cognee_minio_bucket] FAILED ({exc.__class__.__name__}: {exc})",
            file=sys.stderr,
        )
        print(
            f"[ensure_cognee_minio_bucket] is cognee-raw-minio up? curl {endpoint}/minio/health/live",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
