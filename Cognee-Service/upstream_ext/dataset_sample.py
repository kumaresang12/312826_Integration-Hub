"""HTTP wrapper to sample a dataset's document text (for dataset-level routing).

Mounted onto the upstream cognee FastAPI app by ``run_upstream_cognee.py``
alongside the other ``upstream_ext`` wrappers. Enterprise-Memory uses this in
DATASET routing granularity: instead of classifying every file at upload, EM
asks here for a random SAMPLE of the dataset's documents, classifies that sample
with its own cascade, takes a majority vote, and applies one store_type to the
whole dataset. See docs/document_routing_store_types.md.

Contract (POST /api/v1/datasets/sample_text)::

    {"dataset_name": "EM-DS-230301", "k": 25, "max_bytes": 1048576}

Returns::

    {
      "dataset": "EM-DS-230301",
      "total": 200,                 # documents in the dataset
      "sampled": 25,                # documents returned below
      "documents": [
        {"name": "charter.pdf", "content_b64": "<base64 raw bytes (truncated)>"},
        ...
      ]
    }

The raw bytes are read from each ``Data`` item's ``raw_data_location`` and
truncated to ``max_bytes`` to keep the payload small (the classifier only samples
the head of a document anyway).
"""

from __future__ import annotations

import base64
import logging
import os
import random
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from cognee.modules.users.methods import get_authenticated_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])

# Hard ceiling per document so a few huge files can't blow up the response.
_MAX_BYTES_CAP = 4 * 1024 * 1024


class SampleTextRequest(BaseModel):
    dataset_name: str
    k: int = Field(default=10, ge=1)
    max_bytes: int = Field(default=1024 * 1024, ge=1024)


def _filename(data: Any) -> str:
    """Reconstruct a filename WITH extension (cognee stores name without it)."""
    name = str(getattr(data, "name", "") or "")
    ext = getattr(data, "extension", None)
    if name and ext and not name.lower().endswith(f".{str(ext).lstrip('.').lower()}"):
        return f"{name}.{str(ext).lstrip('.')}"
    if not name:
        loc = getattr(data, "raw_data_location", None)
        if loc:
            return os.path.basename(str(loc))
    return name or "document"


def _read_bytes(data: Any, max_bytes: int) -> bytes | None:
    """Read up to ``max_bytes`` from a Data item's raw_data_location."""
    loc = getattr(data, "raw_data_location", None)
    if not loc:
        return None
    path = str(loc)
    if path.startswith("file://"):
        path = path[len("file://"):]
    try:
        with open(path, "rb") as fh:
            return fh.read(max_bytes)
    except OSError as exc:
        logger.warning("[DATASET-SAMPLE] could not read %r: %s", path, exc)
        return None


@router.post("/sample_text")
async def sample_text(
    payload: SampleTextRequest,
    user=Depends(get_authenticated_user),
) -> dict[str, Any]:
    """Return raw bytes for a random sample of a dataset's documents."""
    from cognee.modules.data.methods import get_authorized_dataset_by_name
    from cognee.modules.data.methods.get_dataset_data import get_dataset_data

    dataset = await get_authorized_dataset_by_name(payload.dataset_name, user, "read")
    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail=f"dataset {payload.dataset_name!r} not found or not readable",
        )

    data_items = await get_dataset_data(dataset_id=dataset.id)
    total = len(data_items or [])
    if total == 0:
        return {"dataset": payload.dataset_name, "total": 0, "sampled": 0, "documents": []}

    max_bytes = min(int(payload.max_bytes), _MAX_BYTES_CAP)
    k = min(int(payload.k), total)
    sample = random.sample(list(data_items), k)

    documents: list[dict[str, str]] = []
    for d in sample:
        raw = _read_bytes(d, max_bytes)
        if raw is None:
            continue
        documents.append(
            {
                "name": _filename(d),
                "content_b64": base64.b64encode(raw).decode("ascii"),
            }
        )

    logger.info(
        "[DATASET-SAMPLE] dataset=%s total=%d requested_k=%d readable=%d",
        payload.dataset_name, total, k, len(documents),
    )
    return {
        "dataset": payload.dataset_name,
        "total": total,
        "sampled": len(documents),
        "documents": documents,
    }
