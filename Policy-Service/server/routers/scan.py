"""Stage-1 collection policy scan route."""
from __future__ import annotations

from fastapi import APIRouter

from ..models import ScanRequest, ScanResponse
from ..scan import run_scan

router = APIRouter(prefix="/v1", tags=["scan"])


@router.post("/scan", response_model=ScanResponse)
async def scan_collection(payload: ScanRequest) -> ScanResponse:
    """Orchestrate raw then vector policy phases for a collection.

    EM writes documents to the draft store, assembles context after Cognify,
    and persists alerts from the returned violations.
    """
    return await run_scan(payload)
