"""Fast, dependency-light reset of the upstream Cognee state.

Unlike reset_cognee_state.py (which imports the whole cognee package and calls
cognee.forget — slow and prone to hanging on low-RAM boxes), this script does
NOT import cognee at all. It:

  1. DROPs + CREATEs the Postgres relational DB (asyncpg only).
  2. Deletes the embedded vector (LanceDB) + graph (Kuzu) stores under
     SYSTEM_ROOT_DIRECTORY, plus DATA_ROOT_DIRECTORY and CACHE_ROOT_DIRECTORY.

PREREQUISITE: the upstream cognee server MUST be stopped (otherwise the DB drop
will block on active connections and the store files are locked).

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
    reset_stores()
    print("[reset] DONE. Start the upstream server to recreate the schema.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
