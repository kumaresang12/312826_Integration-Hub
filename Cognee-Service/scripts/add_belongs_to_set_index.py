"""Backfill the ``belongs_to_set`` INVERTED index on existing Milvus collections.

New collections get this index automatically (MilvusAdapter.create_vector_index).
This one-shot, idempotent migration adds it to collections created BEFORE the
change, so app-scoped search (``array_contains_any/all(belongs_to_set, ...)``)
uses an index lookup instead of a full scan — without a re-cognify.

For each collection that has a ``belongs_to_set`` field and no index on it:
release -> create INVERTED index. Safe to run repeatedly.

Usage:
  python scripts/add_belongs_to_set_index.py
Env (optional): VECTOR_DB_URL (default http://localhost:19530), VECTOR_DB_KEY.
"""
from __future__ import annotations

import os

from pymilvus import MilvusClient

URI = os.getenv("VECTOR_DB_URL", "http://localhost:19530")
TOKEN = os.getenv("VECTOR_DB_KEY", "") or None

client = MilvusClient(uri=URI, token=TOKEN) if TOKEN else MilvusClient(uri=URI)


def has_field(coll: str, field: str) -> bool:
    try:
        desc = client.describe_collection(coll)
    except Exception as exc:  # noqa: BLE001
        print(f"  ! describe failed for {coll}: {exc}")
        return False
    return any(f.get("name") == field for f in desc.get("fields", []))


def has_index(coll: str, field: str) -> bool:
    try:
        return field in set(client.list_indexes(collection_name=coll))
    except Exception:  # noqa: BLE001
        return False


def main() -> None:
    collections = client.list_collections()
    print(f"found {len(collections)} collection(s)")
    created = skipped = 0
    for coll in collections:
        if not has_field(coll, "belongs_to_set"):
            continue
        if has_index(coll, "belongs_to_set"):
            print(f"  = {coll}: index already present")
            skipped += 1
            continue
        try:
            # Index build requires the collection not be loaded.
            try:
                client.release_collection(coll)
            except Exception:  # noqa: BLE001
                pass
            params = client.prepare_index_params()
            params.add_index(field_name="belongs_to_set", index_type="INVERTED")
            client.create_index(collection_name=coll, index_params=params)
            print(f"  + {coll}: created belongs_to_set INVERTED index")
            created += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  ! {coll}: failed to create index: {exc}")
    print(f"\ndone: {created} created, {skipped} already present")


if __name__ == "__main__":
    main()
