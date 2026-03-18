"""
Agent Registry API - Production Setup
Runs on port 7000 for agent management operations

Includes A2A Protocol support for agent discovery and task delegation.
"""

import sys
from pathlib import Path

# Load environment variables from .env file FIRST
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# Add parent's src directory to path for relative imports within reinvention_ai_integration_hub
src_path = Path(__file__).parent.parent / "src" / "reinvention_ai_integration_hub"
sys.path.insert(0, str(src_path))

# Now add the full parent src directory for top-level package imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Also add the package directory so bare internal imports (e.g. "from services.xxx") resolve correctly
sys.path.insert(0, str(Path(__file__).parent.parent / "src" / "reinvention_ai_integration_hub"))

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Any, Dict, List, Optional
import logging
from datetime import datetime
import os

from reinvention_ai_integration_hub.services.agent_registry_service import get_agent_registry_service
from reinvention_ai_integration_hub.services.workflow_matching_service import WorkflowMatchingService
from reinvention_ai_integration_hub.models.agent_registry import AgentRegistry, AgentRegistryCreate, AgentRegistryUpdate

# A2A Protocol router
from reinvention_ai_integration_hub.agent_matching.a2a.discovery_service import router as a2a_discovery_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Agent Registry API",
    description="""
Agent management and registry API with A2A Protocol support.

## A2A Protocol Endpoints
- `/.well-known/agent.json` - Standard A2A agent discovery
- `/v1/a2a/agents` - Discover agents by skills and capabilities
- `/v1/a2a/agents/{agent_id}` - Get agent card by ID
- `/v1/a2a/match/skills` - Match agents by skill requirements

## Agent Registry Endpoints
- `/v1/agents` - List and manage agents
- `/v1/workflows/match` - Match workflow steps to agents
""",
    version="2.0.0"
)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include A2A discovery router
app.include_router(a2a_discovery_router, tags=["A2A Discovery"])

# Initialize Agent Registry Service (with 5-minute cache TTL)
agent_registry_service = get_agent_registry_service(cache_ttl_seconds=300)
workflow_matching_service = WorkflowMatchingService(agent_registry_service)


@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup"""
    logger.info("Starting Agent Registry API...")
    logger.info("Connecting to PostgreSQL for agent registry...")
    logger.info("Loading Agent Registry into memory cache...")
    logger.info("A2A Protocol discovery endpoints enabled")
    logger.info("Agent Registry API ready on port 7000")


@app.get("/")
async def root():
    """API information endpoint"""
    return {
        "service": "Agent Registry API",
        "status": "healthy",
        "version": "2.0.0",
        "port": 7000,
        "a2a_protocol": {
            "version": "1.0",
            "discovery": "/.well-known/agent.json",
            "agents": "/v1/a2a/agents",
            "skill_match": "/v1/a2a/match/skills"
        },
        "endpoints": {
            "health": "/health",
            "agents": "/v1/agents",
            "agent_by_id": "/v1/agents/{agent_id}",
            "hyperscalar_agents": "/v1/agents/type/hyperscalar",
            "framework_agents": "/v1/agents/type/framework",
            "cache_stats": "/v1/agents/cache/stats",
            "workflow_match": "/v1/workflows/match"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Agent Registry API",
        "port": 7000
    }


# ============================================================================
# AGENT REGISTRY ENDPOINTS
# ============================================================================

@app.get("/v1/agents", response_model=list[AgentRegistry])
async def get_all_agents(
    active_only: bool = True,
    agent_type: Optional[str] = None,
    provider: Optional[str] = None
):
    """
    Get all agents from the registry
    
    Query Parameters:
        - active_only: Return only active agents (default: true)
        - agent_type: Filter by agent type (hyperscalar or framework)
        - provider: Filter by provider (aws_bedrock, azure_ai_foundry, etc.)
    """
    try:
        if agent_type:
            agents = agent_registry_service.get_agents_by_type(agent_type, active_only=active_only)
        elif provider:
            agents = agent_registry_service.get_agents_by_provider(provider, active_only=active_only)
        else:
            agents = agent_registry_service.get_all_agents(active_only=active_only)
        
        return agents
        
    except Exception as e:
        logger.error(f"Error fetching agents: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching agents: {str(e)}")


@app.get("/v1/agents/{agent_id}", response_model=AgentRegistry)
async def get_agent_by_id(agent_id: str):
    """
    Get a specific agent by ID
    
    Path Parameters:
        - agent_id: Agent identifier
    """
    try:
        agent = agent_registry_service.get_agent_by_id(agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
        
        return agent
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching agent: {str(e)}")


@app.get("/v1/agents/type/hyperscalar", response_model=list[AgentRegistry])
async def get_hyperscalar_agents(active_only: bool = True):
    """
    Get all hyperscalar agents (AWS Bedrock, Azure AI Foundry, GCP Agent)
    
    Query Parameters:
        - active_only: Return only active agents (default: true)
    """
    try:
        agents = agent_registry_service.get_hyperscalar_agents(active_only=active_only)
        return agents
        
    except Exception as e:
        logger.error(f"Error fetching hyperscalar agents: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching hyperscalar agents: {str(e)}")


@app.get("/v1/agents/type/framework", response_model=list[AgentRegistry])
async def get_framework_agents(active_only: bool = True):
    """
    Get all framework agents (LangGraph, CrewAI)
    
    Query Parameters:
        - active_only: Return only active agents (default: true)
    """
    try:
        agents = agent_registry_service.get_framework_agents(active_only=active_only)
        return agents
        
    except Exception as e:
        logger.error(f"Error fetching framework agents: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching framework agents: {str(e)}")


@app.post("/v1/agents", response_model=dict)
async def create_agent(agent: AgentRegistryCreate):
    """
    Create a new agent in the registry
    
    Request Body: AgentRegistryCreate model
    """
    try:
        success = agent_registry_service.create_agent(agent)
        
        if success:
            return {"message": f"Agent created successfully: {agent.agent_id}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to create agent")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error creating agent: {str(e)}")


@app.patch("/v1/agents/{agent_id}", response_model=dict)
async def update_agent(agent_id: str, agent_update: AgentRegistryUpdate):
    """
    Update an existing agent
    
    Path Parameters:
        - agent_id: Agent identifier
    
    Request Body: AgentRegistryUpdate model (partial update)
    """
    try:
        success = agent_registry_service.update_agent(agent_id, agent_update)
        
        if success:
            return {"message": f"Agent updated successfully: {agent_id}"}
        else:
            raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error updating agent: {str(e)}")


@app.delete("/v1/agents/{agent_id}", response_model=dict)
async def delete_agent(agent_id: str):
    """
    Delete an agent from the registry
    
    Path Parameters:
        - agent_id: Agent identifier
    """
    try:
        success = agent_registry_service.delete_agent(agent_id)
        
        if success:
            return {"message": f"Agent deleted successfully: {agent_id}"}
        else:
            raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error deleting agent: {str(e)}")


@app.post("/v1/agents/{agent_id}/deactivate", response_model=dict)
async def deactivate_agent(agent_id: str):
    """
    Deactivate an agent (soft delete)
    
    Path Parameters:
        - agent_id: Agent identifier
    """
    try:
        success = agent_registry_service.deactivate_agent(agent_id)
        
        if success:
            return {"message": f"Agent deactivated successfully: {agent_id}"}
        else:
            raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deactivating agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error deactivating agent: {str(e)}")


@app.post("/v1/agents/{agent_id}/activate", response_model=dict)
async def activate_agent(agent_id: str):
    """
    Activate an agent
    
    Path Parameters:
        - agent_id: Agent identifier
    """
    try:
        success = agent_registry_service.activate_agent(agent_id)
        
        if success:
            return {"message": f"Agent activated successfully: {agent_id}"}
        else:
            raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activating agent: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error activating agent: {str(e)}")


@app.get("/v1/agents/cache/stats")
async def get_cache_stats():
    """
    Get cache statistics for the agent registry
    """
    try:
        stats = agent_registry_service.get_cache_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error fetching cache stats: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching cache stats: {str(e)}")


@app.post("/v1/agents/cache/invalidate", response_model=dict)
async def invalidate_cache():
    """
    Manually invalidate the agent registry cache
    """
    try:
        agent_registry_service.invalidate_cache()
        return {"message": "Cache invalidated successfully"}
        
    except Exception as e:
        logger.error(f"Error invalidating cache: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error invalidating cache: {str(e)}")



@app.post("/v1/workflows/match", response_model=Dict[str, Any])
async def match_workflow(
    workflow_payload: List[Dict[str, Any]],
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant identifier"),
):
    """
    Match workflow steps to the best available agents using Hybrid LLM + A2A matching.
    
    This endpoint uses a two-stage approach:
    1. LLM infers required skills from workflow step descriptions
    2. A2A Client Agent scores agents using capability-based matching
    
    Returns matches with scores, matched skills, and justifications.
    """
    try:
        print(f"[agent_registry_app] /v1/workflows/match called for tenant={tenant_id} with {len(workflow_payload)} steps")
        return await workflow_matching_service.get_serialised_matches_from_json_hybrid(
            workflow_payload,
            tenant_id=tenant_id,
            model_name=os.getenv("CHAT_MODEL"),
        )
    except ValueError as e:
        logger.error(f"Invalid workflow payload: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Invalid workflow payload: {str(e)}")
    except Exception as e:
        logger.error(f"Error matching workflow: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error matching workflow: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7000)
