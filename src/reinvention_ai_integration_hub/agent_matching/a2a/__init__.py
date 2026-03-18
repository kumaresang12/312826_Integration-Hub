"""
A2A (Agent-to-Agent) Protocol Module
=====================================

This module implements the A2A Protocol for agent discovery and task delegation.

Note: Agent matching is performed by SingleShotAgentMatcher (LLM-based ranking).
This module focuses on task delegation and lifecycle management for matched agents.

Components:
- discovery_service: Agent discovery and well-known endpoint
- a2a_client_agent: Client agent for task delegation
- a2a_sdk_adapter: Adapter for official a2a-sdk integration
- Models in models/a2a_protocol.py

Usage:
    from agent_matching.a2a import get_a2a_client_agent, get_agent_card_service
    from agent_matching.single_shot_agent_matcher import SingleShotAgentMatcher
    
    # Get agent matching via LLM
    matcher = SingleShotAgentMatcher(...)
    matches = matcher.plan(workflow)  # Returns matched agents
    
    # Get client agent for task delegation
    client = get_a2a_client_agent()
    for match in matches:
        task = await client.delegate_task(requirements, message, agent_match=match)
        result = await client.execute_task(task)
"""

from .discovery_service import (
    AgentCardService,
    get_agent_card_service,
    router as discovery_router,
)

from .a2a_client_agent import (
    A2AClientAgent,
    A2AClientAgentError,
    AgentMatch,
    DelegatedTask,
    TaskDelegationError,
    TaskPriority,
    TaskRequirements,
    get_a2a_client_agent,
)

from .a2a_sdk_adapter import (
    A2ASDKAdapter,
    get_sdk_adapter,
)

__all__ = [
    # Discovery Service
    "AgentCardService",
    "get_agent_card_service",
    "discovery_router",
    
    # Client Agent
    "A2AClientAgent",
    "A2AClientAgentError",
    "AgentMatch",
    "DelegatedTask",
    "TaskDelegationError",
    "TaskPriority",
    "TaskRequirements",
    "get_a2a_client_agent",
    
    # SDK Adapter
    "A2ASDKAdapter",
    "get_sdk_adapter",
]
