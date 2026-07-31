"""Models endpoint — proxies LiteLLM /models to expose available models per tenant.

Priority:
  1. If tenant_config.allowed_models is set, return that list (tenant override)
  2. Otherwise proxy GET {litellm_proxy_url}/models and return LiteLLM's response
"""

import logging

import httpx
from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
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
    """Return the list of models available to this tenant.

    Priority: tenant config allowlist → LiteLLM proxy.
    """
    tenant_config = _tenant_repo.get_tenant_config(tenant_id)
    if not tenant_config:
        raise HTTPException(status_code=404, detail=f"Tenant not found: {tenant_id}")

    # Priority 1: tenant-level allowlist overrides LiteLLM
    if tenant_config.allowed_models:
        logger.info(
            "Serving tenant-level model allowlist for %s (%d models)",
            tenant_id,
            len(tenant_config.allowed_models),
        )
        return {
            "object": "list",
            "data": [
                {"id": "auto", "object": "model"},
                *(
                    {"id": model_id, "object": "model"}
                    for model_id in tenant_config.allowed_models
                    if model_id.lower() != "auto"
                ),
            ],
        }

    # Priority 2: proxy LiteLLM for the full list
    logger.info("No tenant allowlist for %s — proxying LiteLLM /models", tenant_id)
    proxy_url = tenant_config.litellm_proxy_url.rstrip("/")
    api_key = tenant_config.litellm_api_key or ""

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{proxy_url}/models", headers=headers)
            resp.raise_for_status()
            body = resp.json()
            data = body.get("data", [])
            # Prepend "Auto" so it always appears first in the model list
            if not any(m.get("id", "").lower() == "auto" for m in data):
                data = [{"id": "Auto", "object": "model"}, *data]
            return {**body, "data": data}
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
