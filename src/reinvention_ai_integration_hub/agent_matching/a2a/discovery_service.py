"""
A2A Discovery Service
Implements A2A Protocol agent discovery via .well-known/agent.json and skill-based queries.

Reference: https://google.github.io/A2A/
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from models.a2a_protocol import (
    A2AAgentCard,
    A2AAgentCapabilities,
    A2AAgentProvider,
    A2AAgentSkill,
    AgentDiscoveryQuery,
    AgentDiscoveryResult,
    SupportedInterface,
    ProtocolBinding,
    convert_legacy_agent_card_to_a2a,
)
from models.agent_registry import AgentRegistry
from services.agent_registry_service import get_agent_registry_service

# SDK Adapter for a2a-sdk integration
try:
    from reinvention_ai_integration_hub.agent_matching.a2a.a2a_sdk_adapter import (
        A2ASDKAdapter,
        get_sdk_adapter,
    )
except ImportError:
    from agent_matching.a2a.a2a_sdk_adapter import (
        A2ASDKAdapter,
        get_sdk_adapter,
    )

logger = logging.getLogger(__name__)

# Create router for well-known and discovery endpoints
router = APIRouter()


class AgentCardService:
    """Service for building and serving A2A Agent Cards"""

    def __init__(self):
        self.agent_registry_service = get_agent_registry_service()

    def build_agent_card(self, agent: AgentRegistry) -> A2AAgentCard:
        """
        Build a full A2A-compliant Agent Card from an AgentRegistry entry.
        
        Args:
            agent: AgentRegistry model instance
            
        Returns:
            A2AAgentCard with all A2A-required fields
        """
        # Build supported interfaces from runtime config
        interfaces = []
        if agent.runtime and agent.runtime.get("http_config"):
            base_url = agent.runtime["http_config"].get("base_url")
            if base_url:
                interfaces.append(SupportedInterface(
                    url=base_url,
                    protocolBinding=ProtocolBinding.HTTP_JSON,
                    protocolVersion=agent.protocol_version or "1.0"
                ))
        elif agent.url:
            interfaces.append(SupportedInterface(
                url=agent.url,
                protocolBinding=ProtocolBinding.HTTP_JSON,
                protocolVersion=agent.protocol_version or "1.0"
            ))

        # Build provider
        provider = None
        if agent.provider:
            # Map provider enum to organization name
            provider_names = {
                "aws_bedrock": "Amazon Web Services",
                "azure_ai_foundry": "Microsoft",
                "vertex_ai": "Google Cloud",
                "langgraph": "LangChain",
                "crewai": "CrewAI"
            }
            provider = A2AAgentProvider(
                organization=provider_names.get(str(agent.provider), str(agent.provider))
            )

        # Build capabilities
        capabilities = A2AAgentCapabilities()
        if agent.agent_card and isinstance(agent.agent_card, dict):
            caps = agent.agent_card.get("capabilities", {})
            capabilities = A2AAgentCapabilities(
                streaming=caps.get("streaming", False),
                pushNotifications=caps.get("pushNotifications", False),
                stateTransitionHistory=caps.get("stateTransitionHistory", False)
            )

        # Build skills with full A2A structure
        skills = []
        if agent.skills:
            for skill_data in agent.skills:
                if isinstance(skill_data, dict):
                    skills.append(A2AAgentSkill(
                        id=skill_data.get("id", skill_data.get("name", "")),
                        name=skill_data.get("name", ""),
                        description=skill_data.get("description"),
                        tags=skill_data.get("tags", []),
                        examples=skill_data.get("examples", []),
                        inputModes=skill_data.get("inputModes", ["text/plain"]),
                        outputModes=skill_data.get("outputModes", ["text/plain"])
                    ))

        # Convert input/output modes to MIME types
        input_modes = self._convert_modes_to_mime(agent.supported_input_modes or ["text"])
        output_modes = self._convert_modes_to_mime(agent.supported_output_modes or ["text"])

        # Get documentation URL from agent_card if available
        doc_url = None
        if agent.agent_card and isinstance(agent.agent_card, dict):
            doc_url = agent.agent_card.get("documentationUrl")

        # Get URL from runtime or fallback to url field
        agent_url = None
        if agent.runtime and agent.runtime.get("http_config"):
            agent_url = agent.runtime["http_config"].get("base_url")
        if not agent_url:
            agent_url = agent.url

        return A2AAgentCard(
            agentId=agent.agent_id,
            name=agent.agent_name,
            description=agent.description or "",
            version=agent.version,
            supportedInterfaces=interfaces,
            url=agent_url,
            provider=provider,
            capabilities=capabilities,
            skills=skills,
            defaultInputModes=input_modes,
            defaultOutputModes=output_modes,
            documentationUrl=doc_url
        )

    def _convert_modes_to_mime(self, modes: List[str]) -> List[str]:
        """Convert simple mode names to MIME types"""
        mime_map = {
            "text": "text/plain",
            "image": "image/png",
            "audio": "audio/wav",
            "video": "video/mp4",
            "file": "application/octet-stream",
            "json": "application/json"
        }
        result = []
        for mode in modes:
            if "/" in mode:
                # Already a MIME type
                result.append(mode)
            else:
                result.append(mime_map.get(mode, f"application/{mode}"))
        return result

    def get_agent_card(self, agent_id: str) -> Optional[A2AAgentCard]:
        """Get A2A Agent Card by agent ID"""
        agent = self.agent_registry_service.get_agent_by_id(agent_id)
        if not agent:
            return None
        return self.build_agent_card(agent)

    def get_all_agent_cards(
        self,
        active_only: bool = True
    ) -> List[A2AAgentCard]:
        """Get all A2A Agent Cards"""
        agents = self.agent_registry_service.get_all_agents(active_only=active_only)
        return [self.build_agent_card(agent) for agent in agents]

    def get_sdk_agent_card(self, agent_id: str):
        """
        Get A2A Agent Card in SDK format by agent ID.
        
        Uses the a2a-sdk types for compatibility with SDK clients.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            SDK AgentCard or None if not found or SDK not available
        """
        card = self.get_agent_card(agent_id)
        if card is None:
            return None
        
        adapter = get_sdk_adapter()
        return adapter.to_sdk_agent_card(card)

    def get_all_sdk_agent_cards(self, active_only: bool = True):
        """
        Get all A2A Agent Cards in SDK format.
        
        Args:
            active_only: Only return active agents
            
        Returns:
            List of SDK AgentCards (empty if SDK not available)
        """
        cards = self.get_all_agent_cards(active_only=active_only)
        adapter = get_sdk_adapter()
        return adapter.to_sdk_agent_cards(cards)

    def discover_agents(
        self,
        query: AgentDiscoveryQuery
    ) -> AgentDiscoveryResult:
        """
        Discover agents based on A2A query parameters.
        
        Args:
            query: Discovery query with skill, tags, input/output modes, capabilities
            
        Returns:
            AgentDiscoveryResult with matching agents
        """
        all_cards = self.get_all_agent_cards()
        matching = []

        for card in all_cards:
            # Filter by skill
            if query.skill:
                skill_match = any(
                    query.skill.lower() in s.id.lower() or
                    query.skill.lower() in s.name.lower()
                    for s in card.skills
                )
                if not skill_match:
                    continue

            # Filter by tags
            if query.tags:
                card_tags = set()
                for skill in card.skills:
                    card_tags.update(skill.tags)
                if not any(tag in card_tags for tag in query.tags):
                    continue

            # Filter by input modes
            if query.inputModes:
                if not card.matches_input_modes(query.inputModes):
                    continue

            # Filter by capabilities
            if query.capabilities:
                caps = card.capabilities
                if query.capabilities.get("streaming") and not caps.streaming:
                    continue
                if query.capabilities.get("pushNotifications") and not caps.pushNotifications:
                    continue

            # Filter by provider
            if query.provider:
                if not card.provider or query.provider.lower() not in card.provider.organization.lower():
                    continue

            matching.append(card)

        return AgentDiscoveryResult(
            agents=matching,
            total=len(matching),
            query=query
        )


# Singleton service instance
_agent_card_service: Optional[AgentCardService] = None


def get_agent_card_service() -> AgentCardService:
    """Get or create the AgentCardService singleton"""
    global _agent_card_service
    if _agent_card_service is None:
        _agent_card_service = AgentCardService()
    return _agent_card_service


# =============================================================================
# API ENDPOINTS
# =============================================================================


@router.get(
    "/.well-known/agent.json",
    response_model=A2AAgentCard,
    summary="Get Agent Card (A2A Discovery)",
    description="Standard A2A discovery endpoint. Returns the Agent Card for a specific agent."
)
async def get_well_known_agent_card(
    agentId: str = Query(..., description="Agent ID to get the card for")
):
    """
    A2A standard discovery endpoint.
    
    Returns the Agent Card for the specified agent, following the A2A Protocol
    specification for agent discovery.
    
    Usage: GET /.well-known/agent.json?agentId=aws-bedrock-001
    """
    service = get_agent_card_service()
    card = service.get_agent_card(agentId)
    
    if not card:
        raise HTTPException(
            status_code=404,
            detail=f"Agent with ID '{agentId}' not found"
        )
    
    return card


@router.get(
    "/.well-known/agent-card.json",
    response_model=A2AAgentCard,
    summary="Get Agent Card (LiteLLM Compatible)",
    description="LiteLLM-compatible A2A discovery endpoint at /.well-known/agent-card.json"
)
async def get_agent_card_litellm(
    agentId: str = Query(..., description="Agent ID to get the card for")
):
    """
    LiteLLM-compatible A2A discovery endpoint.
    
    This endpoint follows the LiteLLM A2A Gateway specification for agent discovery.
    It returns the same Agent Card format as the standard A2A endpoint.
    
    Reference: https://docs.litellm.ai/docs/a2a_gateway
    
    Usage: GET /.well-known/agent-card.json?agentId=aws-bedrock-001
    """
    service = get_agent_card_service()
    card = service.get_agent_card(agentId)
    
    if not card:
        raise HTTPException(
            status_code=404,
            detail=f"Agent with ID '{agentId}' not found"
        )
    
    return card


@router.get(
    "/v1/a2a/agents",
    response_model=AgentDiscoveryResult,
    summary="Discover Agents (A2A)",
    description="Discover agents based on skills, capabilities, and other criteria."
)
async def discover_agents(
    skill: Optional[str] = Query(None, description="Filter by skill ID or name"),
    tags: Optional[str] = Query(None, description="Comma-separated list of tags to filter by"),
    inputModes: Optional[str] = Query(None, description="Comma-separated required input MIME types"),
    outputModes: Optional[str] = Query(None, description="Comma-separated required output MIME types"),
    streaming: Optional[bool] = Query(None, description="Filter by streaming capability"),
    provider: Optional[str] = Query(None, description="Filter by provider organization")
):
    """
    Discover agents based on A2A criteria.
    
    This endpoint allows capability-based discovery of agents, matching the A2A
    Protocol pattern for finding suitable agents for a task.
    """
    service = get_agent_card_service()
    
    # Build query
    capabilities = {}
    if streaming is not None:
        capabilities["streaming"] = streaming
    
    query = AgentDiscoveryQuery(
        skill=skill,
        tags=tags.split(",") if tags else [],
        inputModes=inputModes.split(",") if inputModes else [],
        outputModes=outputModes.split(",") if outputModes else [],
        capabilities=capabilities,
        provider=provider
    )
    
    return service.discover_agents(query)


@router.get(
    "/v1/a2a/agents/{agent_id}",
    response_model=A2AAgentCard,
    summary="Get Agent Card by ID",
    description="Get the full A2A Agent Card for a specific agent."
)
async def get_agent_card_by_id(agent_id: str):
    """Get the A2A Agent Card for a specific agent by ID."""
    service = get_agent_card_service()
    card = service.get_agent_card(agent_id)
    
    if not card:
        raise HTTPException(
            status_code=404,
            detail=f"Agent with ID '{agent_id}' not found"
        )
    
    return card


@router.get(
    "/v1/a2a/agents/{agent_id}/skills",
    response_model=List[A2AAgentSkill],
    summary="Get Agent Skills",
    description="Get the list of skills for a specific agent."
)
async def get_agent_skills(agent_id: str):
    """Get the skills for a specific agent."""
    service = get_agent_card_service()
    card = service.get_agent_card(agent_id)
    
    if not card:
        raise HTTPException(
            status_code=404,
            detail=f"Agent with ID '{agent_id}' not found"
        )
    
    return card.skills


class SkillMatchRequest(BaseModel):
    """Request to find agents matching specific skills"""
    skills: List[str]
    inputModes: Optional[List[str]] = None
    outputModes: Optional[List[str]] = None
    requireAll: bool = False  # True = agent must have ALL skills, False = any skill


class SkillMatchResult(BaseModel):
    """Result of skill matching"""
    agent: A2AAgentCard
    matchedSkills: List[A2AAgentSkill]
    matchScore: float  # 0.0 to 1.0


@router.post(
    "/v1/a2a/match/skills",
    response_model=List[SkillMatchResult],
    summary="Match Agents by Skills",
    description="Find agents that match specific skill requirements."
)
async def match_agents_by_skills(request: SkillMatchRequest):
    """
    Find agents that match the specified skill requirements.
    
    This is useful for task routing - given a set of required skills,
    find the best-matching agents.
    """
    service = get_agent_card_service()
    all_cards = service.get_all_agent_cards()
    
    results = []
    
    for card in all_cards:
        matched_skills = []
        
        for skill in card.skills:
            for required_skill in request.skills:
                if (required_skill.lower() in skill.id.lower() or
                    required_skill.lower() in skill.name.lower()):
                    # Check input/output mode compatibility
                    input_ok = True
                    output_ok = True
                    
                    if request.inputModes:
                        input_ok = any(
                            mode in skill.inputModes
                            for mode in request.inputModes
                        )
                    
                    if request.outputModes:
                        output_ok = any(
                            mode in skill.outputModes
                            for mode in request.outputModes
                        )
                    
                    if input_ok and output_ok:
                        matched_skills.append(skill)
                    break
        
        if matched_skills:
            # Check if all skills are required
            if request.requireAll and len(matched_skills) < len(request.skills):
                continue
            
            # Calculate match score
            score = len(matched_skills) / len(request.skills)
            
            results.append(SkillMatchResult(
                agent=card,
                matchedSkills=matched_skills,
                matchScore=score
            ))
    
    # Sort by match score descending
    results.sort(key=lambda x: x.matchScore, reverse=True)
    
    return results
