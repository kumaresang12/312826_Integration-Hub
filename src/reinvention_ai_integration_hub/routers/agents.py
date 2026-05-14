"""Agent registry endpoints — used by the UI to fetch agent details by ID."""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from services.agent_registry_service import AgentRegistryService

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
