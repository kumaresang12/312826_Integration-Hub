"""
Journey worker: runs JourneyWorkflow and journey/ manifest-event activities on task queue journey-executor.
Kafka path is added so manifest_event_emitter can resolve the producer when activities run.
"""
import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Optional

from temporalio.client import Client
from temporalio.worker import Worker

from app.services.journey_workflow import JourneyWorkflow
from app.services.journey_activities import (
    execute_tool_activity,
    wait_for_human_approval_activity,
    handle_step_error_activity,
)
from app.services.manifest_event_activities import emit_manifest_event

_worker_file = Path(__file__).resolve()
cwd = Path.cwd()
_possible_kafka_paths = [
    # Check Docker volume mount first
    Path("/kafka"),
    # Then check relative paths
    _worker_file.parent.parent.parent.parent / "kafka",
    cwd.parent / "kafka",
    cwd.parent.parent / "kafka",
    cwd / "kafka",
]
search_path = _worker_file.parent
for _ in range(6):
    _possible_kafka_paths.append(search_path / "kafka")
    if search_path.parent == search_path:
        break
    search_path = search_path.parent
search_path = cwd
for _ in range(6):
    _possible_kafka_paths.append(search_path / "kafka")
    if search_path.parent == search_path:
        break
    search_path = search_path.parent

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

for kafka_path in _possible_kafka_paths:
    if kafka_path.exists() and kafka_path.is_dir() and (kafka_path / "producer" / "kafka_producer.py").exists():
        kafka_parent = str(kafka_path.parent)
        if kafka_parent not in sys.path:
            sys.path.insert(0, kafka_parent)
            logger.info(f"Added kafka path for manifest events: {kafka_parent}")
        break
else:
    logger.warning("Kafka directory not found; manifest event emission may fall back to logging.")


async def run_journey_worker(
    temporal_host: str = "localhost",
    temporal_port: int = 7233,
    namespace: str = "default",
    task_queue: str = "journey-executor",
) -> None:
    client = await Client.connect(f"{temporal_host}:{temporal_port}", namespace=namespace)
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[JourneyWorkflow],
        activities=[
            execute_tool_activity,
            wait_for_human_approval_activity,
            handle_step_error_activity,
            emit_manifest_event,
        ],
        max_concurrent_activities=10,
        max_concurrent_workflow_tasks=5,
    )
    logger.info(f"Starting journey worker: namespace={namespace}, task_queue={task_queue}")
    await worker.run()


if __name__ == "__main__":
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    temporal_port = int(os.getenv("TEMPORAL_PORT", "7233"))
    namespace = os.getenv("NAMESPACE", "default")
    task_queue = os.getenv("TASK_QUEUE", "journey-executor")
    asyncio.run(run_journey_worker(
        temporal_host=temporal_host,
        temporal_port=temporal_port,
        namespace=namespace,
        task_queue=task_queue,
    ))
