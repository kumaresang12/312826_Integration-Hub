"""TEMPORARY upload proxy for test-chat.html.

THIS ROUTER IS DEV-ONLY AND SHOULD BE REMOVED ONCE THE CANVAS OWNS
THE COGNEE UPLOAD FLOW.

In production the canvas posts files straight to the Cognee-Service
sibling app (``POST {COGNEE_BASE_URL}/api/v1/add``) and passes the
resulting dataset name to IH via the existing ``PROJECT_CONTEXT``
block. This router exists only so the bundled ``test-chat.html`` can
do the same thing same-origin (no CORS pain) until the canvas
integration ships.
"""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse

from services.context_builder_service import get_context_builder_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/cognee", tags=["cognee", "temporary"])


@router.get("/datasets")
async def list_datasets() -> list[dict]:
    """List datasets known to the upstream Cognee server.

    Read-only passthrough so test-chat / canvas / ops scripts can
    verify exactly which datasets exist in Cognee before staging a
    search. The most common cause of "answer from wrong document" in
    a Cognee deployment is a stale or contaminated dataset that the
    operator doesn't know about — this endpoint surfaces that state
    in one HTTP round trip.
    """
    pc_cfg = get_context_builder_service().config.project_context
    if pc_cfg.context_backend != "cognee" or pc_cfg.cognee is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Cognee backend not enabled. Set project_context.context_backend"
                "='cognee' and configure cognee.base_url."
            ),
        )
    client = get_context_builder_service()._get_cognee_client(pc_cfg.cognee)
    try:
        return await client.list_datasets()
    except Exception as exc:  # noqa: BLE001
        logger.exception("[COGNEE_PROXY] list_datasets failed")
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/datasets/{dataset_name}/documents", status_code=201)
async def upload_documents(
    dataset_name: str,
    files: list[UploadFile] = File(...),
    run_cognify: bool = Query(default=True),
) -> dict:
    """Forward multipart uploads to the standalone Cognee-Service."""
    pc_cfg = get_context_builder_service().config.project_context
    if pc_cfg.context_backend != "cognee" or pc_cfg.cognee is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Cognee backend not enabled. Set project_context.context_backend"
                "='cognee' and configure cognee.base_url."
            ),
        )

    payloads = [
        (
            f.filename or "unnamed",
            await f.read(),
            f.content_type or "application/octet-stream",
        )
        for f in files
    ]
    client = get_context_builder_service()._get_cognee_client(pc_cfg.cognee)
    try:
        add_resp = await client.add_documents(dataset_name, payloads)
        cognify_resp = await client.cognify(dataset_name) if run_cognify else None
    except Exception as exc:  # noqa: BLE001
        logger.exception("[COGNEE_PROXY] upload failed for dataset=%s", dataset_name)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "dataset": dataset_name,
        "files_ingested": len(payloads),
        "add_response": add_resp,
        "cognify_status": cognify_resp,
    }


@router.get("/datasets/{dataset_name}/graph", response_class=HTMLResponse)
async def get_dataset_graph(dataset_name: str) -> HTMLResponse:
    """Return Cognee's interactive HTML graph for ``dataset_name``.

    Same-origin passthrough so the bundled ``test-chat.html`` can embed
    the graph in an ``<iframe>`` without paying for the proxy's CORS
    config. Body is a fully self-contained HTML document (inline CSS +
    JS) — no XHR needed by the consumer.

    Errors are mapped honestly: 404 if the dataset doesn't exist
    upstream, 502 for anything else (transport, auth, render).
    """
    pc_cfg = get_context_builder_service().config.project_context
    if pc_cfg.context_backend != "cognee" or pc_cfg.cognee is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Cognee backend not enabled. Set project_context.context_backend"
                "='cognee' and configure cognee.base_url."
            ),
        )

    client = get_context_builder_service()._get_cognee_client(pc_cfg.cognee)
    try:
        body, content_type = await client.get_graph_html(dataset_name)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        detail = exc.response.text[:240]
        logger.warning(
            "[COGNEE_PROXY] graph upstream HTTP %d for dataset=%s: %s",
            status,
            dataset_name,
            detail,
        )
        # Preserve 404 (dataset missing) and 503 (cognee not configured)
        # verbatim; anything else surfaces as 502 because the proxy
        # itself succeeded but its upstream did not.
        if status in (404, 503):
            raise HTTPException(status_code=status, detail=detail) from exc
        raise HTTPException(status_code=502, detail=detail) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "[COGNEE_PROXY] graph failed for dataset=%s", dataset_name
        )
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return HTMLResponse(content=body, media_type=content_type)
