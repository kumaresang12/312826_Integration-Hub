"""HTTP wrapper to delete a SINGLE document from a dataset (Cognee-native).

Mounted onto the upstream cognee FastAPI app by ``run_upstream_cognee.py``
alongside the other ``upstream_ext`` wrappers. Enterprise-Memory calls this to
remove one uploaded file's footprint from BOTH the vector store and the graph
using Cognee's own state management — no custom node/edge deletion.

Contract (POST /api/v1/data/delete)::

    {"dataset_name": "EM-DS-230301", "filename": "report.pdf", "mode": "soft"}

Returns::

    {
      "status": "deleted",          # or "not_found"
      "dataset": "EM-DS-230301",
      "filename": "report.pdf",
      "data_id": "3d3f...-...",     # the resolved cognee Data id (null if not found)
      "mode": "soft"
    }

``mode`` is always forced to ``soft`` (safe): it removes the document's chunks +
its owned/orphaned entities and edges from the vector store and graph, while
PRESERVING entities shared with other documents. ``hard`` mode is intentionally
NOT exposed — it also deletes degree-one shared entities and can cause data loss.

Filename resolution mirrors ``dataset_sample.py``: cognee stores ``Data.name``
WITHOUT the extension, so we reconstruct ``name.ext`` (and fall back to the
basename of ``raw_data_location``) to match the filename EM sent.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from cognee.modules.users.methods import get_authenticated_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/data", tags=["data"])


class DeleteDataRequest(BaseModel):
    dataset_name: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    # Only "soft" is honoured; field kept for forward-compat / explicitness.
    mode: str = Field(default="soft")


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


def _matches(data: Any, target: str) -> bool:
    """True when this Data item corresponds to the target filename.

    Cognee's loaders (audio -> transcript, video, Docling) RENAME the stored
    document (e.g. ``Audio transcript.wav`` -> ``text_<hash>.txt`` /
    ``tmpXXXX.txt``), so ``Data.name`` no longer holds the original filename.
    We therefore match against every field that could still carry the original
    name, in priority order:

      1. reconstructed ``name.ext`` and its stem
      2. ``raw_data_location`` basename / stem (the stored/processed file)
      3. ``original_data_location`` basename / stem (the PRE-transcode upload —
         this is where an audio/video original filename usually survives)
      4. ``external_metadata`` values (any recorded original-upload filename)
      5. ``original_extension`` fallback: same base name + original extension
    """
    target_l = target.strip().lower()
    if not target_l:
        return False

    def _stem(s: str) -> str:
        return s.rsplit(".", 1)[0] if "." in s else s

    target_stem = _stem(target_l)

    # Gather every candidate string this Data item exposes.
    candidates: set[str] = set()
    full = _filename(data).lower()
    candidates.add(full)
    name = str(getattr(data, "name", "") or "").lower()
    if name:
        candidates.add(name)
    for attr in ("raw_data_location", "original_data_location"):
        loc = getattr(data, attr, None)
        if loc:
            candidates.add(os.path.basename(str(loc)).lower())
    # original_extension lets us reconstruct "<name>.<orig_ext>" for renamed docs
    orig_ext = getattr(data, "original_extension", None)
    if name and orig_ext:
        candidates.add(f"{_stem(name)}.{str(orig_ext).lstrip('.').lower()}")
    # external_metadata may carry the original upload filename under various keys
    ext_meta = getattr(data, "external_metadata", None)
    if isinstance(ext_meta, dict):
        for v in ext_meta.values():
            if isinstance(v, str) and v:
                candidates.add(v.strip().lower())
                candidates.add(os.path.basename(v).strip().lower())

    for cand in candidates:
        if not cand:
            continue
        if cand == target_l or _stem(cand) == target_stem:
            return True
    return False


def _debug_fields(data: Any) -> dict[str, Any]:
    """Compact view of a Data item's identifying fields (for miss diagnostics)."""
    return {
        "id": str(getattr(data, "id", "")),
        "name": getattr(data, "name", None),
        "extension": getattr(data, "extension", None),
        "original_extension": getattr(data, "original_extension", None),
        "raw_data_location": os.path.basename(str(getattr(data, "raw_data_location", "") or "")) or None,
        "original_data_location": os.path.basename(str(getattr(data, "original_data_location", "") or "")) or None,
        "external_metadata": getattr(data, "external_metadata", None),
    }


@router.post("/delete")
async def delete_data_item(
    payload: DeleteDataRequest,
    user=Depends(get_authenticated_user),
) -> dict[str, Any]:
    """Delete one document (vectors + graph) from a dataset via Cognee-native state."""
    from cognee.api.v1.datasets.datasets import datasets
    from cognee.modules.data.methods import get_authorized_dataset_by_name
    from cognee.modules.data.methods.get_dataset_data import get_dataset_data

    dataset = await get_authorized_dataset_by_name(payload.dataset_name, user, "write")
    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail=f"dataset {payload.dataset_name!r} not found or not writable",
        )

    data_items = await get_dataset_data(dataset_id=dataset.id)
    match = next((d for d in (data_items or []) if _matches(d, payload.filename)), None)

    if match is None:
        # Log every Data item's identifying fields so a miss shows exactly what
        # cognee stored (e.g. an audio file renamed to text_<hash>.txt) — this is
        # the fastest way to see which field still carries the original name.
        logger.info(
            "[DATA-DELETE] dataset=%s filename=%r -> no matching Data item. "
            "candidates=%s",
            payload.dataset_name, payload.filename,
            [_debug_fields(d) for d in (data_items or [])],
        )
        return {
            "status": "not_found",
            "dataset": payload.dataset_name,
            "filename": payload.filename,
            "data_id": None,
            "mode": "soft",
        }

    data_id = match.id
    try:
        # Always soft: surgically removes this document's chunks + owned/orphaned
        # entities and edges from vector + graph, keeping shared entities alive.
        await datasets.delete_data(
            dataset_id=dataset.id,
            data_id=data_id,
            user=user,
            mode="soft",
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "[DATA-DELETE] dataset=%s filename=%r data_id=%s failed",
            payload.dataset_name, payload.filename, data_id,
        )
        raise HTTPException(
            status_code=502, detail=f"cognee delete_data failed: {exc}"
        ) from exc

    logger.info(
        "[DATA-DELETE] dataset=%s filename=%r data_id=%s -> deleted (soft)",
        payload.dataset_name, payload.filename, data_id,
    )
    return {
        "status": "deleted",
        "dataset": payload.dataset_name,
        "filename": payload.filename,
        "data_id": str(data_id),
        "mode": "soft",
    }
