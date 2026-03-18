"""
Temporal Client for starting workflows
"""
import logging
from typing import Dict, Any, Optional
from temporalio.client import Client

from app.services.temporal_workflow import PlanExecutionWorkflow

logger = logging.getLogger(__name__)


class TemporalWorkflowClient:
    """Client for starting and managing Temporal workflows"""
    
    def __init__(
        self,
        temporal_host: str = "localhost",
        temporal_port: int = 7233,
        namespace: str = "default"
    ):
        """
        Initialize Temporal client.
        
        Args:
            temporal_host: Temporal server host
            temporal_port: Temporal server port
            namespace: Tenant namespace
        """
        self.temporal_host = temporal_host
        self.temporal_port = temporal_port
        self.namespace = namespace
        self._client: Optional[Client] = None
    
    async def connect(self):
        """Connect to Temporal server"""
        if not self._client:
            try:
                self._client = await Client.connect(
                    f"{self.temporal_host}:{self.temporal_port}",
                    namespace=self.namespace,
                )
                logger.info(f"Connected to Temporal namespace: {self.namespace}")
            except Exception as e:
                logger.error(f"Failed to connect to Temporal: {e}")
                raise
    
    async def start_plan_execution(
        self,
        plan: Dict[str, Any],
        session_id: str,
        tenant_id: str,
        journey_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        task_queue: Optional[str] = None
    ) -> str:
        """
        Start plan execution workflow.
        
        Args:
            plan: Plan schema dictionary with name, description, steps, metadata
            session_id: Session identifier
            tenant_id: Tenant identifier
            journey_id: Journey identifier (auto-generated if not provided)
            trace_id: Trace identifier (auto-generated if not provided)
            task_queue: Task queue (defaults to tenant-specific)
            
        Returns:
            Workflow execution ID
        """
        if not self._client:
            await self.connect()
        
        # Use tenant-specific task queue if not provided
        if not task_queue:
            task_queue = f"skyhigh-tasks-{tenant_id}"
        
        # Generate workflow ID
        workflow_id = f"plan-{tenant_id}-{session_id}"
        
        try:
            handle = await self._client.start_workflow(
                PlanExecutionWorkflow.run,
                args=[plan, session_id, tenant_id, journey_id, trace_id],
                id=workflow_id,
                task_queue=task_queue,
            )
            
            logger.info(
                f"Started plan execution workflow {workflow_id} for tenant {tenant_id}, "
                f"session {session_id}, journey {journey_id or 'auto'}"
            )
            
            return handle.id
            
        except Exception as e:
            logger.error(f"Failed to start plan execution workflow: {e}")
            raise
    
    async def get_workflow_result(
        self,
        workflow_id: str,
        timeout: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Get workflow result (waits for completion).
        
        Args:
            workflow_id: Workflow execution ID
            timeout: Timeout in seconds (None for no timeout)
            
        Returns:
            Workflow result
        """
        import asyncio
        
        if not self._client:
            await self.connect()
        
        try:
            handle = self._client.get_workflow_handle(workflow_id)
            if timeout:
                result = await asyncio.wait_for(handle.result(), timeout=timeout)
            else:
                result = await handle.result()
            return result
        except Exception as e:
            logger.error(f"Failed to get workflow result: {e}")
            raise
    
    async def close(self):
        """Close the client connection"""
        # Temporal client doesn't require explicit closing in newer versions
        # Connection is managed automatically
        self._client = None



