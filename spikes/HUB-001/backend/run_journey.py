"""
Start a journey workflow from a compiled JSON file.
Usage: python run_journey.py --compiled-json path/to/compiled.json [--tenant-id X] [--trace-id Y] [--host H] [--port P] [--namespace N] [--task-queue T] [--workflow-id W]
"""
import argparse
import asyncio
import json
import sys
from datetime import timedelta
from pathlib import Path

from temporalio.client import Client

# Ensure app is importable when run from backend/
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.services.journey_workflow import JourneyWorkflow


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run a compiled journey in Temporal")
    parser.add_argument("--compiled-json", required=True, help="Path to compiled journey JSON")
    parser.add_argument("--tenant-id", default=None, help="Tenant ID (default: default)")
    parser.add_argument("--trace-id", default=None, help="Trace ID (default: derived from workflow)")
    parser.add_argument("--host", default="localhost", help="Temporal host")
    parser.add_argument("--port", type=int, default=7233, help="Temporal port")
    parser.add_argument("--namespace", default="default", help="Temporal namespace")
    parser.add_argument("--task-queue", default="journey-executor", help="Task queue")
    parser.add_argument("--workflow-id", default=None, help="Workflow ID (default: journey-{id})")
    parser.add_argument("--wait", action="store_true", help="Wait for result and print it")
    args = parser.parse_args()

    path = Path(args.compiled_json)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    with path.open("r", encoding="utf-8") as f:
        compiled = json.load(f)
    journey_id = compiled.get("id", "unknown")
    workflow_id = args.workflow_id or f"journey-{journey_id}"

    client = await Client.connect(f"{args.host}:{args.port}", namespace=args.namespace)
    handle = await client.start_workflow(
        JourneyWorkflow.run,
        args=[compiled, args.tenant_id, args.trace_id],
        id=workflow_id,
        task_queue=args.task_queue,
        execution_timeout=timedelta(hours=1),
    )
    print(f"Started workflow {workflow_id} for journey {journey_id}")
    if args.wait:
        result = await handle.result()
        print("Result:", result)


if __name__ == "__main__":
    asyncio.run(main())
