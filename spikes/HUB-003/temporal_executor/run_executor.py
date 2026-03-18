"""
CLI entrypoint for running journey workflows in Temporal.
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from temporal_executor.client import JourneyExecutor, run_journey_from_file, start_worker
from temporal_executor.config import TemporalConfig


async def main():
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Temporal Executor for Journey Workflows",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start a worker (run this in a separate terminal)
  python run_executor.py worker
  
  # Execute a compiled journey
  python run_executor.py execute compiled_outputs/compiled.json
  
  # Execute with custom Temporal config
  python run_executor.py execute compiled.json --host localhost --port 7233
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Worker command
    worker_parser = subparsers.add_parser("worker", help="Start Temporal worker")
    worker_parser.add_argument("--host", default="localhost", help="Temporal server host")
    worker_parser.add_argument("--port", type=int, default=7233, help="Temporal server port")
    worker_parser.add_argument("--namespace", default="default", help="Temporal namespace")
    worker_parser.add_argument("--task-queue", default="journey-executor", help="Task queue name")
    
    # Execute command
    execute_parser = subparsers.add_parser("execute", help="Execute a compiled journey")
    execute_parser.add_argument("compiled_journey", help="Path to compiled journey JSON file")
    execute_parser.add_argument("--host", default="localhost", help="Temporal server host")
    execute_parser.add_argument("--port", type=int, default=7233, help="Temporal server port")
    execute_parser.add_argument("--namespace", default="default", help="Temporal namespace")
    execute_parser.add_argument("--task-queue", default="journey-executor", help="Task queue name")
    execute_parser.add_argument("--workflow-id", help="Custom workflow ID")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Create config
    config = TemporalConfig(
        host=args.host,
        port=args.port,
        namespace=args.namespace,
        task_queue=getattr(args, "task_queue", "journey-executor")
    )
    
    if args.command == "worker":
        # Start worker
        print(f"Starting Temporal worker...")
        print(f"  Host: {config.host}:{config.port}")
        print(f"  Namespace: {config.namespace}")
        print(f"  Task Queue: {config.task_queue}")
        print(f"\nNote: Make sure Temporal server is running!")
        print(f"  Start with: temporal server start-dev")
        print(f"  Web UI: http://localhost:8233")
        print("\nPress Ctrl+C to stop the worker\n")
        await start_worker(config)
    
    elif args.command == "execute":
        # Execute journey
        compiled_path = Path(args.compiled_journey)
        if not compiled_path.exists():
            print(f"Error: File not found: {compiled_path}", file=sys.stderr)
            sys.exit(1)
        
        print(f"Executing journey from: {compiled_path}")
        print(f"Connecting to Temporal at {config.host}:{config.port}")
        print(f"\nNote: Make sure Temporal server is running!")
        print(f"  Start with: temporal server start-dev")
        print()
        
        try:
            result = await run_journey_from_file(compiled_path, config)
            
            print("\n" + "=" * 60)
            print("WORKFLOW EXECUTION COMPLETED")
            print("=" * 60)
            print(f"\nStatus: {result.get('status')}")
            print(f"Journey ID: {result.get('journey_id')}")
            print(f"Executed Steps: {len(result.get('executed_steps', []))}")
            print(f"\nExecuted Step IDs:")
            for step_id in result.get('executed_steps', []):
                print(f"  - {step_id}")
            print("\n" + "=" * 60)
            
        except Exception as e:
            print(f"\nError executing workflow: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())