"""
Script to check workflow status and task queues
"""
import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from temporalio.client import Client

async def check_workflows():
    """Check workflows and task queues"""
    try:
        client = await Client.connect(
            "localhost:7233",
            namespace="default",
        )
        
        print("Connected to Temporal")
        print("=" * 60)
        
        # List open workflows
        print("\nOpen Workflows:")
        print("-" * 60)
        open_workflows = []
        async for workflow in client.list_workflows('WorkflowType = "PlanExecutionWorkflow" AND ExecutionStatus = "Running"'):
            open_workflows.append(workflow)
            print(f"  ID: {workflow.id}")
            print(f"  Type: {workflow.workflow_type}")
            print(f"  Status: {workflow.status}")
            print()
        
        print(f"Total open workflows: {len(open_workflows)}")
        
        # Try to get task queue info
        print("\n" + "=" * 60)
        print("Task Queue Information:")
        print("-" * 60)
        
        # Check common task queues
        task_queues = [
            "skyhigh-tasks-acme",
            "skyhigh-tasks-contoso", 
            "skyhigh-tasks-default",
            "skyhigh-tasks"
        ]
        
        for tq in task_queues:
            try:
                # Get workflow handle to check task queue
                # Note: This is a workaround - Temporal Python SDK doesn't have direct task queue query
                print(f"  Task Queue: {tq}")
            except Exception as e:
                print(f"  Task Queue {tq}: Error - {e}")
        
        # Count workflows by status
        print("\n" + "=" * 60)
        print("Workflow Summary:")
        print("-" * 60)
        
        all_workflows = []
        async for workflow in client.list_workflows('WorkflowType = "PlanExecutionWorkflow"'):
            all_workflows.append(workflow)
        
        print(f"Total workflows: {len(all_workflows)}")
        
        # Group by status
        by_status = {}
        for wf in all_workflows:
            status = str(wf.status)
            by_status[status] = by_status.get(status, 0) + 1
        
        for status, count in by_status.items():
            print(f"  {status}: {count}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_workflows())






