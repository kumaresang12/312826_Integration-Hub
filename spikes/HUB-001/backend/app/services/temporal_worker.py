"""
Temporal Worker Implementation
Handles workflow and activity execution with tenant namespace support.
Plan workflow no longer emits to Kafka; manifest events use JourneyWorkflow + skyhigh.manifest.events.v1.
"""
import asyncio
import logging
import os
import sys
from typing import Optional
from temporalio.client import Client
from temporalio.worker import Worker

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

from app.services.temporal_workflow import PlanExecutionWorkflow
from app.services.temporal_activities import StepExecutionActivity

logger = logging.getLogger(__name__)


class TemporalWorker:
    """Temporal worker with tenant namespace support"""
    
    def __init__(
        self,
        temporal_host: str = "localhost",
        temporal_port: int = 7233,
        namespace: str = "default",
        task_queue: str = "skyhigh-tasks"
    ):
        """
        Initialize Temporal worker.
        
        Args:
            temporal_host: Temporal server host
            temporal_port: Temporal server port
            namespace: Tenant namespace
            task_queue: Task queue name (can be tenant-specific)
        """
        self.temporal_host = temporal_host
        self.temporal_port = temporal_port
        self.namespace = namespace
        self.task_queue = task_queue
        self.client: Optional[Client] = None
        self.worker: Optional[Worker] = None
    
    async def connect(self):
        """Connect to Temporal server"""
        try:
            self.client = await Client.connect(
                f"{self.temporal_host}:{self.temporal_port}",
                namespace=self.namespace,
            )
            logger.info(f"Connected to Temporal namespace: {self.namespace}")
        except Exception as e:
            logger.error(f"Failed to connect to Temporal: {e}")
            raise
    
    async def start(self):
        """Start the worker"""
        if not self.client:
            await self.connect()
        
        step_activity = StepExecutionActivity()
        activities = [step_activity.execute_step]
        
        # Log registered activities for debugging
        activity_names = [activity.__name__ if hasattr(activity, '__name__') else str(activity) for activity in activities]
        logger.info(f"Registering activities: {activity_names}")
        
        self.worker = Worker(
            self.client,
            task_queue=self.task_queue,
            workflows=[PlanExecutionWorkflow],
            activities=activities,
            max_concurrent_activities=10,
            max_concurrent_workflow_tasks=5,
        )
        
        logger.info(
            f"Starting worker for namespace {self.namespace}, "
            f"task_queue {self.task_queue}, "
            f"workflows=[PlanExecutionWorkflow]"
        )
        
        await self.worker.run()
    
    async def stop(self):
        """Stop the worker"""
        if self.worker:
            self.worker.shutdown()
        if self.client:
            await self.client.close()
        logger.info("Worker stopped")


async def run_worker(
    namespace: str = "default",
    task_queue: str = "skyhigh-tasks",
    temporal_host: str = "localhost",
    temporal_port: int = 7233
):
    """
    Run a Temporal worker.
    
    Args:
        namespace: Tenant namespace
        task_queue: Task queue name
        temporal_host: Temporal server host
        temporal_port: Temporal server port
    """
    worker = TemporalWorker(
        temporal_host=temporal_host,
        temporal_port=temporal_port,
        namespace=namespace,
        task_queue=task_queue
    )
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Shutting down worker...")
        await worker.stop()


if __name__ == "__main__":
    import sys
    
    # Read from environment variables or command line arguments
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    temporal_port = int(os.getenv("TEMPORAL_PORT", "7233"))
    namespace = os.getenv("NAMESPACE") or (sys.argv[1] if len(sys.argv) > 1 else "default")
    task_queue = os.getenv("TASK_QUEUE") or (sys.argv[2] if len(sys.argv) > 2 else f"skyhigh-tasks-{namespace}")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger.info(f"Starting worker with namespace={namespace}, task_queue={task_queue}, host={temporal_host}:{temporal_port}")
    
    asyncio.run(run_worker(
        namespace=namespace,
        task_queue=task_queue,
        temporal_host=temporal_host,
        temporal_port=temporal_port
    ))

