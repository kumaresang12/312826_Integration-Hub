"""Agent registry endpoints — used by the UI to fetch agent details by ID."""

import logging
from typing import Optional

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from models.agent_registry import (
    AgentRegistryCreate,
    AgentUploadResponse,
    ManifestType,
)
from services.agent_registry_service import AgentRegistryService
from services.manifest_transformer import transform_marketplace_manifest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/agents", tags=["agents"])

# Shared service instance — maintains its own in-memory cache
_agent_registry_service = AgentRegistryService()


@router.get("/{agent_id}")
async def get_agent(
    agent_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
):
    """
    Return full agent details for a given agent_id.

    Used by the UI to display agent information for agents referenced
    in the slim execution payload (which carries only agentId).
    """
    agent = _agent_registry_service.get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")

    # Validate agent belongs to the requesting tenant
    if agent.tenant_id and agent.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")

    return agent


@router.get("")
async def list_agents(
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    active_only: bool = True,
):
    """
    Return all agents in the registry for the given tenant.

    Used by the UI to render the agent marketplace / selection panel.
    """
    agents = _agent_registry_service.get_agents_by_tenant(
        tenant_id, active_only=active_only
    )
    return {"agents": agents, "total": len(agents)}


@router.post("", status_code=201, response_model=AgentUploadResponse)
async def create_agent(
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    manifest_type: Optional[ManifestType] = Query(
        default=None,
        description="Manifest type: 'marketplace' for SynOps format needing transformation, "
        "or omit for standard Integration Hub format.",
    ),
    body: dict = Body(...),
):
    """
    Register a new agent in the registry.

    - If `manifest_type=marketplace`: accepts a SynOps marketplace manifest,
      transforms it to IH format, attempts dynamic agent card fetch, and stores it.
    - If `manifest_type` is omitted: accepts data in standard Integration Hub format
      (same schema as sample_agents.json) and stores directly.

    Returns 409 if an agent with the same agent_id already exists.
    """
    try:
        if manifest_type == ManifestType.MARKETPLACE:
            # Transform marketplace manifest to IH format. The caller token is
            # used for the marketplace token exchange when fetching an
            # authenticated agent card.
            agent_create = await transform_marketplace_manifest(
                body, tenant_id, token_claims.token_str
            )
            agent_card_fetched = bool(agent_create.agent_card and agent_create.agent_card.get("name"))
        else:
            # Standard format — validate directly via Pydantic
            # Inject tenant_id from header if not in body
            if "tenant_id" not in body:
                body["tenant_id"] = tenant_id
            try:
                agent_create = AgentRegistryCreate(**body)
            except Exception as e:
                raise HTTPException(
                    status_code=422,
                    detail=f"Validation error: {str(e)}",
                )
            agent_card_fetched = False

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Check for duplicate
    if _agent_registry_service.agent_exists(agent_create.agent_id):
        raise HTTPException(
            status_code=409,
            detail=f"Agent with id '{agent_create.agent_id}' already exists.",
        )

    # Persist to database
    success = _agent_registry_service.create_agent(agent_create)
    if not success:
        raise HTTPException(
            status_code=500,
            detail="Failed to create agent. Check server logs for details.",
        )

    return AgentUploadResponse(
        agent_id=agent_create.agent_id,
        agent_name=agent_create.agent_name,
        status="created",
        message=(
            f"Agent '{agent_create.agent_name}' registered successfully"
            + (" (agent card fetched dynamically)" if agent_card_fetched else "")
        ),
        agent_card_fetched=agent_card_fetched,
    )
