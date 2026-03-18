"""
A2A Task Delegation & Execution Layer
======================================

An A2A Protocol-compliant agent that handles task delegation and execution
for pre-matched agents following the Agent-to-Agent (A2A) communication pattern.

This layer focuses purely on:
1. Task delegation to matched remote agents
2. Task execution and state management
3. Lifecycle tracking (submitted → working → completed/failed)
4. Remote agent URL resolution via .well-known endpoints

Agent discovery and matching are handled externally by SingleShotAgentMatcher (LLM-based).
This class receives pre-matched agents and focuses on task coordination with remote agents.

Reference: https://google.github.io/A2A/
"""

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

import httpx

from models.a2a_protocol import (
    A2AAgentCard,
    A2AAgentSkill,
    AgentDiscoveryQuery,
    TaskArtifact,
    TaskMessage,
    TaskState,
)
from agent_matching.a2a.discovery_service import get_agent_card_service, AgentCardService

# SDK imports for A2A Protocol compatibility
try:
    from a2a.client import A2ACardResolver
    from a2a.types import AgentCard as SDKAgentCard
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    A2ACardResolver = None
    SDKAgentCard = None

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


class TaskPriority(str, Enum):
    """Task priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class TaskRequirements:
    """
    Requirements for a task that needs to be assigned to an agent.
    Used by the A2A Client Agent to find suitable remote agents.
    """
    # Task description
    description: str
    
    # Required skills (at least one must match)
    required_skills: List[str] = field(default_factory=list)
    
    # Preferred skills (nice to have, improves match score)
    preferred_skills: List[str] = field(default_factory=list)
    
    # Input/output requirements
    input_modes: List[str] = field(default_factory=lambda: ["text/plain"])
    output_modes: List[str] = field(default_factory=lambda: ["text/plain"])
    
    # Capability requirements
    requires_streaming: bool = False
    requires_push_notifications: bool = False
    requires_state_history: bool = False
    
    # Provider preference (optional)
    preferred_providers: List[str] = field(default_factory=list)
    
    # Tags for matching
    tags: List[str] = field(default_factory=list)
    
    # Priority
    priority: TaskPriority = TaskPriority.NORMAL
    
    # Timeout in seconds
    timeout_seconds: int = 300
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Expanded keywords (populated by keyword expander for semantic matching)
    expanded_keywords: List[str] = field(default_factory=list)


@dataclass
class AgentMatch:
    """Result of matching an agent to task requirements"""
    agent_card: A2AAgentCard
    match_score: float  # 0.0 to 1.0
    matched_skills: List[A2AAgentSkill]
    justification: str
    score_breakdown: Dict[str, float] = field(default_factory=dict)  # Component scores for logging
    
    def __lt__(self, other: "AgentMatch"):
        return self.match_score < other.match_score


@dataclass
class DelegatedTask:
    """
    A task delegated to a remote agent.
    Tracks the full lifecycle following A2A protocol.
    """
    # Task identity
    task_id: str
    agent_id: str
    agent_card: A2AAgentCard
    
    # Requirements that led to this assignment
    requirements: TaskRequirements
    
    # Match information
    match: AgentMatch
    
    # Current state
    state: TaskState = TaskState.SUBMITTED
    state_history: List[Dict[str, Any]] = field(default_factory=list)
    
    # Messages and artifacts
    messages: List[TaskMessage] = field(default_factory=list)
    artifacts: List[TaskArtifact] = field(default_factory=list)
    
    # Error information
    error: Optional[str] = None
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    def record_state_transition(
        self,
        new_state: TaskState,
        reason: Optional[str] = None
    ):
        """Record a state transition"""
        self.state_history.append({
            "from": self.state.value,
            "to": new_state.value,
            "timestamp": datetime.utcnow().isoformat(),
            "reason": reason
        })
        self.state = new_state
        self.updated_at = datetime.utcnow()
        
        if new_state in (TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELED):
            self.completed_at = datetime.utcnow()


class A2AClientAgentError(Exception):
    """Base exception for A2A Client Agent errors"""
    pass


class TaskDelegationError(A2AClientAgentError):
    """Raised when task delegation fails"""
    pass


class A2AClientAgent:
    """
    A2A Protocol Task Delegation & Execution Agent.
    
    Handles task delegation and execution for agents pre-matched by SingleShotAgentMatcher.
    This class focuses purely on:
    - Delegating matched tasks to remote agents
    - Executing tasks via A2A Protocol
    - Managing task lifecycle and state
    - Resolving remote agent endpoints
    
    Agent discovery and ranking are handled by SingleShotAgentMatcher (LLM-based).
    Agents are provided to this class already matched and ranked for the workflow.
    
    Usage:
        ```python
        # Get agent matches from LLM matcher
        matcher = SingleShotAgentMatcher(...)
        step_matches = matcher.plan(workflow)  # Returns ranked agents per step
        
        # Use client to delegate tasks to matched agents
        client = A2AClientAgent()
        for match in step_matches:
            task = await client.delegate_task(
                requirements=requirements,
                message="Execute this workflow step...",
                agent_match=match  # Pre-matched by LLM
            )
            result = await client.execute_task(task)
        ```
    """
    
    def __init__(
        self,
        agent_card_service: Optional[AgentCardService] = None,
        http_client: Optional[httpx.AsyncClient] = None
    ):
        """
        Initialize the A2A Task Delegation Agent.
        
        Args:
            agent_card_service: Service for agent discovery (uses singleton if not provided)
            http_client: Async HTTP client for remote calls
        """
        self._agent_card_service = agent_card_service or get_agent_card_service()
        self._http_client = http_client
        
        # Task tracking
        self._active_tasks: Dict[str, DelegatedTask] = {}
        
        # Callbacks for task events
        self._on_task_created: List[Callable[[DelegatedTask], None]] = []
        self._on_task_updated: List[Callable[[DelegatedTask], None]] = []
        self._on_task_completed: List[Callable[[DelegatedTask], None]] = []
        
        logger.info(f"A2AClientAgent initialized")
    
    async def __aenter__(self):
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=60.0)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._http_client:
            await self._http_client.aclose()
    
    # =========================================================================
    # SDK INTEGRATION
    # =========================================================================
    
    @property
    def is_sdk_available(self) -> bool:
        """Check if a2a-sdk is available."""
        return SDK_AVAILABLE
    
    async def resolve_remote_agent_card(self, agent_url: str) -> Optional[A2AAgentCard]:
        """
        Resolve an agent card from a remote agent's well-known endpoint.
        
        Uses the official a2a-sdk A2ACardResolver when available,
        falling back to direct HTTP fetch if SDK is not installed.
        
        Args:
            agent_url: Base URL of the remote agent
            
        Returns:
            A2AAgentCard or None if resolution fails
        """
        if SDK_AVAILABLE and A2ACardResolver:
            try:
                # Use SDK card resolver
                async with A2ACardResolver(httpx.AsyncClient()) as resolver:
                    sdk_card = await resolver.get_agent_card(agent_url)
                    if sdk_card:
                        adapter = get_sdk_adapter()
                        return adapter.from_sdk_agent_card(sdk_card)
            except Exception as e:
                logger.warning(f"SDK card resolution failed for {agent_url}: {e}")
        
        # Fallback to direct fetch
        return await self._fetch_agent_card_direct(agent_url)
    
    async def _fetch_agent_card_direct(self, agent_url: str) -> Optional[A2AAgentCard]:
        """
        Directly fetch agent card from well-known endpoint.
        
        Fallback method when SDK is not available.
        
        Args:
            agent_url: Base URL of the remote agent
            
        Returns:
            A2AAgentCard or None if fetch fails
        """
        try:
            if self._http_client is None:
                self._http_client = httpx.AsyncClient(timeout=30.0)
            
            # Try standard well-known path
            card_url = f"{agent_url.rstrip('/')}/.well-known/agent.json"
            response = await self._http_client.get(card_url)
            
            if response.status_code == 200:
                data = response.json()
                return A2AAgentCard(**data)
            
            # Try LiteLLM's agent-card.json path
            card_url = f"{agent_url.rstrip('/')}/.well-known/agent-card.json"
            response = await self._http_client.get(card_url)
            
            if response.status_code == 200:
                data = response.json()
                return A2AAgentCard(**data)
                
        except Exception as e:
            logger.error(f"Failed to fetch agent card from {agent_url}: {e}")
        
        return None

    # =========================================================================
    # DISCOVERY
    # =========================================================================
    
    def discover_agents(
        self,
        query: Optional[AgentDiscoveryQuery] = None
    ) -> List[A2AAgentCard]:
        """
        Discover available remote agents.
        
        Args:
            query: Optional discovery query to filter agents
            
        Returns:
            List of A2A Agent Cards
        """
        if query:
            result = self._agent_card_service.discover_agents(query)
            return result.agents
        else:
            return self._agent_card_service.get_all_agent_cards()
    
    def discover_agents_by_skill(
        self,
        skill: str,
        input_modes: Optional[List[str]] = None
    ) -> List[A2AAgentCard]:
        """
        Discover agents that have a specific skill.
        
        Args:
            skill: Skill ID or name to search for
            input_modes: Required input MIME types
            
        Returns:
            List of matching Agent Cards
        """
        query = AgentDiscoveryQuery(
            skill=skill,
            inputModes=input_modes or []
        )
        result = self._agent_card_service.discover_agents(query)
        return result.agents
    
    # =========================================================================
    # TASK DELEGATION
    # =========================================================================
    
    async def delegate_task(
        self,
        requirements: TaskRequirements,
        message: str,
        agent_match: AgentMatch
    ) -> DelegatedTask:
        """
        Delegate a task to a remote agent.
        
        This follows the A2A task delegation pattern:
        1. Agent match is provided (matched externally, typically by SingleShotAgentMatcher)
        2. Send message to initiate task
        3. Track task state
        
        Args:
            requirements: Task requirements
            message: Initial message/prompt for the task
            agent_match: Pre-selected agent match (required, typically from LLM matcher)
            
        Returns:
            DelegatedTask with task tracking information
            
        Raises:
            TaskDelegationError: If task delegation fails
        """
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Create task message
        task_message = TaskMessage(
            role="user",
            content=message,
            metadata=requirements.metadata
        )
        
        # Create delegated task
        task = DelegatedTask(
            task_id=task_id,
            agent_id=agent_match.agent_card.agentId or agent_match.agent_card.name,
            agent_card=agent_match.agent_card,
            requirements=requirements,
            match=agent_match,
            messages=[task_message]
        )
        
        # Record initial state
        task.record_state_transition(TaskState.SUBMITTED, "Task delegated to agent")
        
        # Store task
        self._active_tasks[task_id] = task
        
        # Notify listeners
        for callback in self._on_task_created:
            try:
                callback(task)
            except Exception as e:
                logger.error(f"Error in task created callback: {e}")
        
        logger.info(
            f"Task {task_id} delegated to agent {task.agent_id} "
            f"(match score: {agent_match.match_score:.2f})"
        )
        
        # In a real implementation, this would send the request to the remote agent
        # For now, we track the task locally for integration with the LLM matcher
        
        return task
    
    async def execute_task(
        self,
        task: DelegatedTask
    ) -> DelegatedTask:
        """
        Execute a delegated task by calling the remote agent.
        
        This actually sends the request to the remote agent's endpoint
        and waits for a response.
        
        Args:
            task: The delegated task to execute
            
        Returns:
            Updated task with results
        """
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=task.requirements.timeout_seconds)
        
        agent_url = task.agent_card.get_primary_url()
        if not agent_url:
            task.record_state_transition(TaskState.FAILED, "No agent URL available")
            task.error = "Agent has no accessible URL"
            return task
        
        # Transition to working state
        task.record_state_transition(TaskState.WORKING, "Sending request to agent")
        
        # Notify listeners
        for callback in self._on_task_updated:
            try:
                callback(task)
            except Exception as e:
                logger.error(f"Error in task updated callback: {e}")
        
        try:
            # Build request payload
            # Note: The actual payload format depends on the agent's expected API
            # This is a generic JSON payload that should work with most agents
            payload = {
                "task_id": task.task_id,
                "message": task.messages[-1].content if task.messages else "",
                "metadata": task.requirements.metadata
            }
            
            # Send request
            response = await self._http_client.post(
                agent_url,
                json=payload,
                timeout=task.requirements.timeout_seconds
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Add response as agent message
                agent_message = TaskMessage(
                    role="agent",
                    content=result.get("content", result),
                    metadata=result.get("metadata", {})
                )
                task.messages.append(agent_message)
                
                # Create artifact from result
                artifact = TaskArtifact(
                    id=str(uuid.uuid4()),
                    name="response",
                    mimeType="application/json",
                    data=result
                )
                task.artifacts.append(artifact)
                
                # Transition to completed
                task.record_state_transition(TaskState.COMPLETED, "Task completed successfully")
                
            else:
                task.record_state_transition(
                    TaskState.FAILED,
                    f"Agent returned status {response.status_code}"
                )
                task.error = f"HTTP {response.status_code}: {response.text[:200]}"
                
        except httpx.TimeoutException:
            task.record_state_transition(TaskState.FAILED, "Request timed out")
            task.error = "Request to agent timed out"
            
        except Exception as e:
            task.record_state_transition(TaskState.FAILED, str(e))
            task.error = str(e)
            logger.error(f"Error executing task {task.task_id}: {e}")
        
        # Notify completion listeners
        if task.state in (TaskState.COMPLETED, TaskState.FAILED):
            for callback in self._on_task_completed:
                try:
                    callback(task)
                except Exception as e:
                    logger.error(f"Error in task completed callback: {e}")
        
        return task
    
    def get_task(self, task_id: str) -> Optional[DelegatedTask]:
        """Get a task by ID"""
        return self._active_tasks.get(task_id)
    
    def get_all_tasks(
        self,
        state: Optional[TaskState] = None
    ) -> List[DelegatedTask]:
        """
        Get all tasks, optionally filtered by state.
        
        Args:
            state: Filter by task state
            
        Returns:
            List of tasks
        """
        tasks = list(self._active_tasks.values())
        
        if state:
            tasks = [t for t in tasks if t.state == state]
        
        return tasks
    
    async def cancel_task(
        self,
        task_id: str,
        reason: Optional[str] = None
    ) -> Optional[DelegatedTask]:
        """
        Cancel a task.
        
        Args:
            task_id: Task ID to cancel
            reason: Cancellation reason
            
        Returns:
            Updated task or None if not found
        """
        task = self._active_tasks.get(task_id)
        if not task:
            return None
        
        if task.state in (TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELED):
            return task  # Already in terminal state
        
        task.record_state_transition(
            TaskState.CANCELED,
            reason or "Task cancelled by client"
        )
        
        return task
    
    # =========================================================================
    # EVENT CALLBACKS
    # =========================================================================
    
    def on_task_created(self, callback: Callable[[DelegatedTask], None]):
        """Register callback for task creation events"""
        self._on_task_created.append(callback)
    
    def on_task_updated(self, callback: Callable[[DelegatedTask], None]):
        """Register callback for task update events"""
        self._on_task_updated.append(callback)
    
    def on_task_completed(self, callback: Callable[[DelegatedTask], None]):
        """Register callback for task completion events"""
        self._on_task_completed.append(callback)
    
    # =============================================================================
    # FACTORY FUNCTION
    # =============================================================================


_client_agent: Optional[A2AClientAgent] = None


def get_a2a_client_agent() -> A2AClientAgent:
    """Get or create the A2A Client Agent singleton"""
    global _client_agent
    if _client_agent is None:
        _client_agent = A2AClientAgent()
    return _client_agent
