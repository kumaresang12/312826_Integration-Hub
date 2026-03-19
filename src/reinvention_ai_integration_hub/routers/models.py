"""Models endpoint — proxies LiteLLM /models to expose available models per tenant."""

import logging

import httpx
from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from repositories.tenant_config_repository import TenantConfigRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["models"])

_tenant_repo = TenantConfigRepository()


@router.get("/models")
async def list_models(
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
):
    """Return the list of models available on the tenant's LiteLLM proxy.

    Proxies ``GET {litellm_proxy_url}/models`` and returns the standard
    OpenAI-compatible response so the frontend can populate a model picker.
    """
    tenant_config = _tenant_repo.get_tenant_config(tenant_id)
    if not tenant_config:
        raise HTTPException(status_code=404, detail=f"Tenant not found: {tenant_id}")

    proxy_url = tenant_config.litellm_proxy_url.rstrip("/")
    api_key = tenant_config.litellm_api_key or ""

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{proxy_url}/models", headers=headers)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as exc:
        logger.error(
            "LiteLLM /models returned %s for tenant %s: %s",
            exc.response.status_code,
            tenant_id,
            exc.response.text,
        )
        raise HTTPException(
            status_code=502,
            detail=f"LiteLLM proxy returned {exc.response.status_code}",
        )
    except httpx.RequestError as exc:
        logger.error("Failed to reach LiteLLM proxy for tenant %s: %s", tenant_id, exc)
        raise HTTPException(
            status_code=502,
            detail="Unable to reach LiteLLM proxy to list models",
        )
