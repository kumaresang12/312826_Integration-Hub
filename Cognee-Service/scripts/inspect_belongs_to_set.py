"""Ad-hoc diagnostic: verify the belongs_to_set filter expression in Milvus.

Runs the same ``array_contains_any(belongs_to_set, ["AIG"])`` expression our
adapter builds, to confirm Milvus filters correctly. Read-only.
"""
from __future__ import annotations

from pymilvus import MilvusClient

URI = "http://localhost:19530"
client = MilvusClient(uri=URI)

coll = next(
    c for c in client.list_collections() if "DocumentChunk_text" in c
)
print("collection:", coll)
client.load_collection(coll)

for expr in (
    'array_contains_any(belongs_to_set, ["AIG"])',
    'array_contains_any(belongs_to_set, ["VASANTHAPURI"])',
):
    print(f"\n=== filter: {expr} ===")
    try:
        rows = client.query(
            collection_name=coll,
            filter=expr,
            output_fields=["id", "text", "belongs_to_set"],
            limit=20,
        )
    except Exception as exc:  # noqa: BLE001
        print("query failed:", exc)
        continue
    print(f"matched {len(rows)} rows")
    for r in rows[:5]:
        snippet = (r.get("text") or "")[:55].replace("\n", " ")
        print(f"  bts={r.get('belongs_to_set')!r:30} text={snippet!r}")
