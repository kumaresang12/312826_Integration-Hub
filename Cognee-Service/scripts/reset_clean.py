"""Fast, dependency-light reset of the upstream Cognee state.

Unlike reset_cognee_state.py (which imports the whole cognee package and calls
cognee.forget — slow and prone to hanging on low-RAM boxes), this script does
NOT import cognee at all. It:

  1. DROPs + CREATEs the Postgres relational DB (asyncpg only).
  2. Deletes the embedded vector (LanceDB) + graph (Kuzu) stores under
     SYSTEM_ROOT_DIRECTORY, plus DATA_ROOT_DIRECTORY and CACHE_ROOT_DIRECTORY.
  3. If VECTOR_DB_PROVIDER=milvus, WIPES the remote Milvus server via its REST
     API (drops every non-default database and every collection in 'default').
     This clears the per-dataset databases / ds_<uuid>__ prefixed collections
     the MilvusDatasetDatabaseHandler creates, which otherwise survive a
     Postgres reset as orphans. Mode-agnostic (covers both
     MILVUS_DATASET_ISOLATION=database and =collection).
  4. If GRAPH_DATABASE_PROVIDER=memgraph, WIPES the remote Memgraph graph over
     Bolt (MATCH (n) DETACH DELETE n). The shared Memgraph graph is not stored
     under SYSTEM_ROOT_DIRECTORY, so it would otherwise survive a reset as
     orphaned graph data.
  5. WIPES MinIO buckets on cognee-raw-minio (:9020): upstream ``cognee-raw``
     plus EM ``em-drafts`` / ``em_store_final`` when configured in
     Cognee-Enterprise-Memory/.env.

PREREQUISITE: the upstream cognee server MUST be stopped (otherwise the DB drop
will block on active connections and the store files are locked). MinIO
(cognee-raw-minio) should be running so object stores can be emptied; if it is
down, MinIO reset is skipped with a warning.

The relational schema is recreated automatically on next server startup
(SKIP_RELATIONAL_MIGRATIONS=true -> Base.metadata.create_all()).

Run with the cognee venv python:
  C:\\Projects\\Reinv.AI\\cognee\\.venv\\Scripts\\python.exe ^
    C:\\Projects\\Reinv.AI\\Branch\\May22\\IH\\Cognee-Service\\scripts\\reset_clean.py
"""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

import asyncpg

# These mirror cognee\.env. Keep in sync if the .env changes.
DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = "postgres123"
DB_NAME = "cognee_db"

STORE_DIRS = [
    Path(r"C:\Projects\Reinv.AI\cognee\system"),
    Path(r"C:\Projects\Reinv.AI\cognee\data"),
    Path(r"C:\Projects\Reinv.AI\cognee\cache"),
]

# Upstream cognee .env — read (not imported) to discover the Milvus endpoint so
# the remote vector store can be wiped alongside the local stores.
COGNEE_ENV = Path(r"C:\Projects\Reinv.AI\cognee\.env")

# EM draft/final MinIO buckets (same cognee-raw-minio instance on :9020).
_REPO_ROOT = Path(__file__).resolve().parents[2]
EM_ENV = _REPO_ROOT / "Cognee-Enterprise-Memory" / ".env"


async def reset_database() -> None:
    conn = await asyncpg.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASSWORD, database="postgres",
    )
    try:
        # Terminate any leftover connections so DROP doesn't block.
        await conn.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = $1 AND pid <> pg_backend_pid()
            """,
            DB_NAME,
        )
        await conn.execute(f'DROP DATABASE IF EXISTS "{DB_NAME}"')
        # IMPORTANT: force UTF8. On Windows the cluster default template1 is
        # often WIN1252, and a bare CREATE DATABASE inherits it -> cognify then
        # fails with UntranslatableCharacterError on chars like '->' (U+2192,
        # bytes e2 86 92). Use template0 so we can override encoding + locale.
        await conn.execute(
            f"CREATE DATABASE \"{DB_NAME}\" WITH ENCODING 'UTF8' "
            f"TEMPLATE template0 LC_COLLATE 'C' LC_CTYPE 'C'"
        )
        enc = await conn.fetchval(
            "SELECT pg_encoding_to_char(encoding) FROM pg_database WHERE datname=$1",
            DB_NAME,
        )
        print(f"[reset] dropped + recreated database '{DB_NAME}' (encoding={enc})")
    finally:
        await conn.close()


def _read_env(path: Path) -> dict[str, str]:
    """Minimal KEY=VALUE .env parser (no cognee/dotenv import)."""
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


async def reset_milvus() -> None:
    """Drop all Milvus databases (except 'default') and all collections in
    'default'. Mode-agnostic full wipe so re-ingest starts from a clean server.

    Skipped unless cognee\\.env has VECTOR_DB_PROVIDER=milvus and a URL. Uses the
    REST API over httpx (works through an HTTP-only Dev Tunnel and against a
    cloud endpoint); failures are warned, not fatal.
    """
    env = _read_env(COGNEE_ENV)
    if env.get("VECTOR_DB_PROVIDER", "").lower() != "milvus":
        print("[reset] Milvus not active (VECTOR_DB_PROVIDER != milvus), skipped")
        return

    url = env.get("VECTOR_DB_URL", "").strip()
    if not url:
        print("[reset] VECTOR_DB_URL not set, skipping Milvus reset")
        return
    token = env.get("VECTOR_DB_KEY", "").strip()

    try:
        import httpx
    except ImportError:
        print("[reset] WARN httpx not available, skipping Milvus reset")
        return

    base = url.rstrip("/")
    if not base.endswith("/v2/vectordb"):
        base = f"{base}/v2/vectordb"
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    async def post(client: "httpx.AsyncClient", path: str, payload: dict) -> object:
        resp = await client.post(path, json=payload)
        resp.raise_for_status()
        body = resp.json()
        if body.get("code") not in (0, 200):
            raise RuntimeError(f"{path} -> {body}")
        return body.get("data")

    try:
        async with httpx.AsyncClient(base_url=base, headers=headers, timeout=60.0) as client:
            databases = await post(client, "/databases/list", {}) or ["default"]
            dropped_colls = 0
            for db in databases:
                collections = await post(client, "/collections/list", {"dbName": db}) or []
                for coll in collections:
                    await post(
                        client, "/collections/drop", {"collectionName": coll, "dbName": db}
                    )
                    dropped_colls += 1
                if db != "default":
                    await post(client, "/databases/drop", {"dbName": db})
            print(
                f"[reset] Milvus wiped: dropped {dropped_colls} collection(s) across "
                f"{len(databases)} database(s)"
            )
    except Exception as exc:  # noqa: BLE001
        print(f"[reset] WARN Milvus reset failed (continuing): {exc}")


async def reset_memgraph() -> None:
    """Wipe the shared Memgraph graph (MATCH (n) DETACH DELETE n) over Bolt.

    Skipped unless cognee\\.env has GRAPH_DATABASE_PROVIDER=memgraph and a URL.
    Uses the neo4j Bolt driver; failures are warned, not fatal.
    """
    env = _read_env(COGNEE_ENV)
    if env.get("GRAPH_DATABASE_PROVIDER", "").lower() != "memgraph":
        print("[reset] Memgraph not active (GRAPH_DATABASE_PROVIDER != memgraph), skipped")
        return

    url = env.get("GRAPH_DATABASE_URL", "").strip()
    if not url:
        print("[reset] GRAPH_DATABASE_URL not set, skipping Memgraph reset")
        return

    username = env.get("GRAPH_DATABASE_USERNAME", "").strip()
    password = env.get("GRAPH_DATABASE_PASSWORD", "").strip()
    auth = (username, password) if username and password else None

    try:
        from neo4j import AsyncGraphDatabase
    except ImportError:
        print("[reset] WARN neo4j driver not available, skipping Memgraph reset")
        return

    try:
        driver = AsyncGraphDatabase.driver(url, auth=auth)
        try:
            async with driver.session() as session:
                await session.run("MATCH (n) DETACH DELETE n")
            print(f"[reset] Memgraph wiped (MATCH (n) DETACH DELETE n) at {url}")
        finally:
            await driver.close()
    except Exception as exc:  # noqa: BLE001
        print(f"[reset] WARN Memgraph reset failed (continuing): {exc}")


def _minio_buckets_to_wipe(cognee_env: dict[str, str], em_env: dict[str, str]) -> list[str]:
    """Collect unique MinIO bucket names from cognee + EM env."""
    buckets: list[str] = []
    raw = cognee_env.get("COGNEE_MINIO_BUCKET") or cognee_env.get("STORAGE_S3_BUCKET", "cognee-raw")
    if raw:
        buckets.append(raw)
    draft_enabled = em_env.get("EM_DRAFT_STORE_ENABLED", "true").lower() == "true"
    if draft_enabled or em_env:
        for key, default in (
            ("EM_DRAFT_MINIO_BUCKET", "em-drafts"),
            ("EM_FINAL_MINIO_BUCKET", "em_store_final"),
        ):
            name = em_env.get(key, default)
            if name and name not in buckets:
                buckets.append(name)
    return buckets


def _get_s3_client(endpoint: str, access_key: str, secret_key: str) -> object | None:
    """Return a boto3 S3 client (direct boto3 or via s3fs)."""
    try:
        import boto3
        from botocore.client import Config

        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4"),
        )
    except ImportError:
        pass

    try:
        import s3fs

        fs = s3fs.S3FileSystem(
            key=access_key,
            secret=secret_key,
            client_kwargs={"endpoint_url": endpoint},
        )
        return fs.s3
    except ImportError:
        return None


def _wipe_minio_bucket(client: object, bucket: str) -> int:
    """Delete all objects in a bucket via boto3 single-object DELETE (MinIO-safe)."""
    removed = 0
    paginator = client.get_paginator("list_objects_v2")  # type: ignore[attr-defined]
    for page in paginator.paginate(Bucket=bucket):
        for obj in page.get("Contents") or []:
            client.delete_object(Bucket=bucket, Key=obj["Key"])  # type: ignore[attr-defined]
            removed += 1
    return removed


def reset_minio() -> None:
    """Empty cognee-raw + EM draft/final buckets on local MinIO (:9020).

    Reads ``COGNEE_MINIO_*`` from cognee\\.env and ``EM_DRAFT_MINIO_*`` /
    ``EM_FINAL_MINIO_BUCKET`` from Cognee-Enterprise-Memory\\.env. Skipped if
    boto3 is unavailable or MinIO is unreachable; failures are warned, not fatal.
    Uses single-object DELETE (not batch DeleteObjects) for MinIO compatibility.
    """
    cognee_env = _read_env(COGNEE_ENV)
    em_env = _read_env(EM_ENV)
    buckets = _minio_buckets_to_wipe(cognee_env, em_env)
    if not buckets:
        print("[reset] no MinIO buckets configured, skipped")
        return

    endpoint = (
        cognee_env.get("COGNEE_MINIO_ENDPOINT")
        or em_env.get("EM_DRAFT_MINIO_ENDPOINT")
        or "http://localhost:9020"
    )
    access_key = (
        cognee_env.get("COGNEE_MINIO_ACCESS_KEY")
        or em_env.get("EM_DRAFT_MINIO_ACCESS_KEY")
        or "minioadmin"
    )
    secret_key = (
        cognee_env.get("COGNEE_MINIO_SECRET_KEY")
        or em_env.get("EM_DRAFT_MINIO_SECRET_KEY")
        or "minioadmin"
    )

    client = _get_s3_client(endpoint, access_key, secret_key)
    if client is None:
        print(
            "[reset] WARN boto3/s3fs not available, skipping MinIO reset "
            "(pip install boto3 or s3fs)"
        )
        return

    try:
        from botocore.exceptions import ClientError
    except ImportError:
        ClientError = Exception  # type: ignore[misc, assignment]

    for bucket in buckets:
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError:
            print(f"[reset] MinIO bucket {bucket!r} (missing, skipped)")
            continue
        try:
            n = _wipe_minio_bucket(client, bucket)
            print(f"[reset] MinIO wiped bucket {bucket!r} ({n} object(s)) at {endpoint}")
        except Exception as exc:  # noqa: BLE001
            print(f"[reset] WARN MinIO wipe failed for {bucket!r} (continuing): {exc}")


def reset_stores() -> None:
    for d in STORE_DIRS:
        if not d.exists():
            print(f"[reset] {d} (missing, skipped)")
            continue
        for child in d.iterdir():
            try:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[reset] WARN could not remove {child}: {exc}")
        print(f"[reset] emptied {d}")


async def main() -> int:
    await reset_database()
    await reset_milvus()
    await reset_memgraph()
    reset_minio()
    reset_stores()
    print("[reset] DONE. Start the upstream server to recreate the schema.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
