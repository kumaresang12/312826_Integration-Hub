"""Per-dataset naming for Turbopuffer namespace prefixes (stdlib only)."""
from __future__ import annotations

from uuid import UUID


def dataset_db_name(dataset_id: UUID) -> str:
    """Per-dataset token — matches Milvus / Memgraph ``ds_<uuid>`` convention."""
    return "ds_" + str(dataset_id).replace("-", "_")
