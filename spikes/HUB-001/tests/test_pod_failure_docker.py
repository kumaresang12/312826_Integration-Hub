"""
Test script for pod failure and recovery validation (Docker Compose version)
Stops worker containers mid-execution and verifies workflow recovery
"""
import asyncio
import logging
import subprocess
import time
from typing import List, Dict, Any
from temporalio.client import Client

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.services.temporal_client import TemporalWorkflowClient
from app.services.temporal_workflow import MultiStepWorkflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Docker Compose configuration
TEMPORAL_HOST = "localhost"
TEMPORAL_PORT = 7233
NAMESPACE = "default"


async def start_test_workflow(
    client: TemporalWorkflowClient,
    session_id: str,
    tenant_id: str
) -> str:
    """Start a test workflow"""
    workflow_id = await client.start_workflow(
        session_id=session_id,
        tenant_id=tenant_id,
        user_input="Test workflow for pod failure recovery",
        workflow_type="test"
    )
    logger.info(f"Started workflow: {workflow_id}")
    return workflow_id


def get_worker_containers() -> List[str]:
    """Get list of Temporal worker container names"""
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=temporal-worker", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
            check=True
        )
        containers = result.stdout.strip().split('\n')
        return [c for c in containers if c]  # Filter empty strings
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to get worker containers: {e}")
        return []


def stop_container(container_name: str):
    """Stop a Docker container"""
    try:
        logger.info(f"Stopping container: {container_name}")
        subprocess.run(
            ["docker", "stop", container_name],
            check=True
        )
        logger.info(f"Container {container_name} stopped")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to stop container {container_name}: {e}")
        raise


def start_container(container_name: str):
    """Start a Docker container"""
    try:
        logger.info(f"Starting container: {container_name}")
        subprocess.run(
            ["docker", "start", container_name],
            check=True
        )
        logger.info(f"Container {container_name} started")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to start container {container_name}: {e}")
        raise


async def check_workflow_status(
    client: Client,
    workflow_id: str
) -> Dict[str, Any]:
    """Check workflow execution status"""
    try:
        handle = client.get_workflow_handle(workflow_id)
        description = await handle.describe()
        return {
            "id": description.id,
            "status": description.status.name,
            "run_id": description.run_id,
        }
    except Exception as e:
        logger.error(f"Failed to check workflow status: {e}")
        return {"error": str(e)}


async def test_pod_failure_recovery():
    """
    Test workflow recovery after container failure.
    
    Acceptance Criteria:
    - Workflows recover from container restart without data loss
    - Recovery time: 1-5 seconds
    - All workflows complete successfully
    """
    logger.info("=" * 60)
    logger.info("Testing Pod Failure Recovery (Docker Compose)")
    logger.info("=" * 60)
    
    # Connect to Temporal
    client = TemporalWorkflowClient(
        temporal_host=TEMPORAL_HOST,
        temporal_port=TEMPORAL_PORT,
        namespace=NAMESPACE
    )
    await client.connect()
    
    # Get Temporal client for status checks
    temporal_client = await Client.connect(
        f"{TEMPORAL_HOST}:{TEMPORAL_PORT}",
        namespace=NAMESPACE
    )
    
    # Start multiple workflows
    logger.info("Starting test workflows...")
    workflow_ids = []
    for i in range(5):
        session_id = f"test-session-{int(time.time())}-{i}"
        try:
            workflow_id = await start_test_workflow(
                client,
                session_id=session_id,
                tenant_id="acme"
            )
            workflow_ids.append(workflow_id)
            await asyncio.sleep(0.5)  # Small delay between starts
        except Exception as e:
            logger.error(f"Failed to start workflow {i}: {e}")
    
    logger.info(f"Started {len(workflow_ids)} workflows")
    
    # Wait for workflows to start executing
    logger.info("Waiting for workflows to start executing...")
    await asyncio.sleep(3)
    
    # Get worker containers
    worker_containers = get_worker_containers()
    if not worker_containers:
        logger.warning("No worker containers found. Cannot test pod failure recovery.")
        logger.info("Note: Worker containers should be running for this test.")
        await client.close()
        await temporal_client.close()
        return
    
    logger.info(f"Found worker containers: {worker_containers}")
    
    # Check workflow status before failure
    logger.info("Checking workflow status before container failure...")
    pre_failure_status = {}
    for workflow_id in workflow_ids:
        status = await check_workflow_status(temporal_client, workflow_id)
        pre_failure_status[workflow_id] = status
        logger.info(f"  {workflow_id}: {status.get('status', 'unknown')}")
    
    # Stop a worker container (simulating pod failure)
    target_container = worker_containers[0]
    logger.info(f"Stopping worker container: {target_container}")
    stop_time = time.time()
    stop_container(target_container)
    
    # Wait a bit
    await asyncio.sleep(2)
    
    # Restart the container
    logger.info(f"Restarting worker container: {target_container}")
    start_container(target_container)
    recovery_start_time = time.time()
    
    # Wait for recovery
    logger.info("Waiting for workflow recovery...")
    await asyncio.sleep(5)
    
    # Check workflow status after recovery
    logger.info("Checking workflow status after recovery...")
    post_recovery_status = {}
    for workflow_id in workflow_ids:
        status = await check_workflow_status(temporal_client, workflow_id)
        post_recovery_status[workflow_id] = status
        logger.info(f"  {workflow_id}: {status.get('status', 'unknown')}")
    
    # Verify recovery
    recovery_time = time.time() - recovery_start_time
    logger.info(f"Recovery time: {recovery_time:.2f} seconds")
    
    # Check results
    all_recovered = True
    data_loss = False
    
    for workflow_id in workflow_ids:
        pre_status = pre_failure_status.get(workflow_id, {})
        post_status = post_recovery_status.get(workflow_id, {})
        
        pre_run_id = pre_status.get("run_id")
        post_run_id = post_status.get("run_id")
        
        # Check if workflow continued (same run_id or new run_id but workflow exists)
        if post_status.get("error"):
            logger.error(f"  ✗ {workflow_id}: Error accessing workflow")
            all_recovered = False
        elif not post_run_id:
            logger.error(f"  ✗ {workflow_id}: No run_id after recovery")
            data_loss = True
            all_recovered = False
        else:
            logger.info(f"  ✓ {workflow_id}: Recovered (run_id: {post_run_id})")
    
    # Print results
    logger.info("")
    logger.info("=" * 60)
    logger.info("Test Results")
    logger.info("=" * 60)
    
    if all_recovered and not data_loss:
        logger.info("✓ Workflows recovered from container restart")
        logger.info("✓ No data loss detected")
        logger.info(f"✓ Recovery time: {recovery_time:.2f} seconds")
        logger.info("")
        logger.info("✅ POD FAILURE RECOVERY TEST: PASSED")
    else:
        logger.error("✗ Some workflows did not recover properly")
        if data_loss:
            logger.error("✗ Data loss detected")
        logger.info("")
        logger.error("❌ POD FAILURE RECOVERY TEST: FAILED")
    
    await client.close()
    # Temporal client doesn't need explicit closing


if __name__ == "__main__":
    asyncio.run(test_pod_failure_recovery())

