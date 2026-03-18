"""
Temporal client for starting and managing journey workflow executions.
"""

import asyncio
import json
import logging
from datetime import timedelta
from pathlib import Path
from typing import Dict, Any, Optional

from temporalio.client import Client, WorkflowHandle
from temporalio.worker import Worker

from temporal_executor.config import TemporalConfig
from temporal_executor.workflows import JourneyWorkflow
from temporal_executor.activities import (
    execute_tool_activity,
    wait_for_human_approval_activity,
    handle_step_error_activity
)

logger = logging.getLogger(__name__)


class JourneyExecutor:
    """
    Executor client for running compiled journey manifests in Temporal.
    """
    
    def __init__(self, config: Optional[TemporalConfig] = None):
        self.config = config or TemporalConfig()
        self.client: Optional[Client] = None
        self.worker: Optional[Worker] = None
    
    async def connect(self):
        """Connect to Temporal server."""
        try:
            connection_string = f"{self.config.host}:{self.config.port}"
            logger.info(f"Connecting to Temporal at {connection_string}...")
            self.client = await Client.connect(
                connection_string,
                namespace=self.config.namespace
            )
            logger.info(f"✓ Connected to Temporal at {connection_string}")
            logger.info(f"  Namespace: {self.config.namespace}")
            logger.info(f"  Task Queue: {self.config.task_queue}")
        except Exception as e:
            logger.error(f"✗ Failed to connect to Temporal: {e}")
            logger.error(f"  Make sure Temporal server is running at {self.config.host}:{self.config.port}")
            logger.error(f"  Start with: temporal server start-dev")
            raise
    
    async def disconnect(self):
        """Disconnect from Temporal server."""
        # Temporal Client doesn't have a close() method - it cleans up automatically
        # Just clear the reference
        self.client = None
    
    async def start_workflow(
        self,
        compiled_journey: Dict[str, Any],
        workflow_id: Optional[str] = None
    ) -> WorkflowHandle:
        """
        Start a journey workflow execution.
        
        Args:
            compiled_journey: Compiled journey dictionary
            workflow_id: Optional workflow ID (defaults to journey ID)
            
        Returns:
            Workflow handle for the started workflow
        """
        if not self.client:
            await self.connect()
        
        journey_id = compiled_journey.get("id", "unknown")
        workflow_id = workflow_id or f"journey-{journey_id}"
        
        handle = await self.client.start_workflow(
            JourneyWorkflow.run,
            compiled_journey,
            id=workflow_id,
            task_queue=self.config.task_queue,
            execution_timeout=timedelta(seconds=self.config.workflow_timeout)
        )
        
        logger.info(f"Started workflow {workflow_id} for journey {journey_id}")
        return handle
    
    async def get_workflow_result(self, workflow_id: str) -> Dict[str, Any]:
        """
        Get the result of a completed workflow.
        
        Args:
            workflow_id: Workflow ID
            
        Returns:
            Workflow execution result
        """
        if not self.client:
            await self.connect()
        
        handle = self.client.get_workflow_handle(workflow_id)
        result = await handle.result()
        return result
    
    async def run_workflow(
        self,
        compiled_journey: Dict[str, Any],
        workflow_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Start a workflow and wait for its completion.
        
        Args:
            compiled_journey: Compiled journey dictionary
            workflow_id: Optional workflow ID
            
        Returns:
            Final workflow execution result
        """
        handle = await self.start_workflow(compiled_journey, workflow_id)
        result = await handle.result()
        return result


async def run_journey_from_file(
    compiled_journey_path: str | Path,
    config: Optional[TemporalConfig] = None
) -> Dict[str, Any]:
    """
    Load a compiled journey from file and execute it.
    
    Args:
        compiled_journey_path: Path to compiled journey JSON file
        config: Optional Temporal configuration
        
    Returns:
        Workflow execution result
    """
    path = Path(compiled_journey_path)
    if not path.exists():
        raise FileNotFoundError(f"Compiled journey file not found: {path}")
    
    with path.open("r", encoding="utf-8") as f:
        compiled_journey = json.load(f)
    
    executor = JourneyExecutor(config)
    try:
        result = await executor.run_workflow(compiled_journey)
        return result
    finally:
        await executor.disconnect()


async def start_worker(config: Optional[TemporalConfig] = None):
    """
    Start a Temporal worker to process workflow and activity tasks.
    
    This should be run in a separate process/container to handle workflow execution.
    
    Args:
        config: Optional Temporal configuration
    """
    config = config or TemporalConfig()
    
    # Connect to Temporal
    connection_string = f"{config.host}:{config.port}"
    logger.info(f"Connecting to Temporal at {connection_string}...")
    
    try:
        client = await Client.connect(
            connection_string,
            namespace=config.namespace
        )
        logger.info(f"✓ Connected to Temporal")
    except Exception as e:
        logger.error(f"✗ Failed to connect to Temporal: {e}")
        logger.error(f"  Make sure Temporal server is running at {connection_string}")
        logger.error(f"  Start with: temporal server start-dev")
        raise
    
    # Create worker
    worker = Worker(
        client,
        task_queue=config.task_queue,
        workflows=[JourneyWorkflow],
        activities=[
            execute_tool_activity,
            wait_for_human_approval_activity,
            handle_step_error_activity
        ]
    )
    
    logger.info(f"Starting Temporal worker...")
    logger.info(f"  Task Queue: {config.task_queue}")
    logger.info(f"  Namespace: {config.namespace}")
    logger.info(f"  Web UI: http://localhost:8233 (if using start-dev)")
    logger.info(f"\nWorker is ready. Waiting for workflow tasks...\n")
    
    try:
        await worker.run()
    except KeyboardInterrupt:
        logger.info("\nWorker stopped by user")
    finally:
        # Temporal Client doesn't have a close() method - it cleans up automatically
        # No explicit cleanup needed
        pass