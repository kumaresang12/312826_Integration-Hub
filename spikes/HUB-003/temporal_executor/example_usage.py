"""
Example script showing how to compile and execute a journey using Temporal.
"""

import asyncio
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.compiler import compile_journey
from temporal_executor.client import JourneyExecutor
from temporal_executor.config import TemporalConfig


async def main():
    """Example: Compile and execute a journey."""
    
    # Step 1: Compile a journey manifest
    print("Step 1: Compiling journey manifest...")
    manifests_dir = Path(__file__).parent.parent / "manifests"
    manifest_path = manifests_dir / "linear_example.json"
    
    try:
        compiled = compile_journey(manifest_path)
        print(f"✓ Compiled journey: {compiled.id}")
    except Exception as e:
        print(f"✗ Compilation failed: {e}")
        return
    
    # Step 2: Convert compiled journey to dictionary
    compiled_dict = {
        "id": compiled.id,
        "name": compiled.name,
        "version": compiled.version,
        "type": compiled.type,
        "description": compiled.description,
        "entry_step_id": compiled.entry_step_id,
        "steps_by_id": {
            step_id: {
                "id": step.id,
                "name": step.name,
                "kind": step.kind,
                "tool": step.tool,
                "params": step.params,
                "next": step.next,
                "on_error": step.on_error,
                "loop": {
                    "mode": step.loop.mode,
                    "condition": step.loop.condition,
                    "collection": step.loop.collection,
                    "maxIterations": step.loop.maxIterations
                } if step.loop else None,
                "human": {
                    "role": step.human.role,
                    "approvalType": step.human.approvalType,
                    "timeout": step.human.timeout,
                    "fallback": step.human.fallback,
                    "formSchema": step.human.formSchema
                } if step.human else None
            }
            for step_id, step in compiled.steps_by_id.items()
        },
        "edges": [
            {
                "source": edge.source,
                "target": edge.target,
                "condition": edge.condition,
                "label": edge.label
            }
            for edge in compiled.edges
        ],
        "metadata": compiled.metadata
    }
    
    # Step 3: Execute using Temporal
    print("\nStep 2: Executing journey in Temporal...")
    print("Note: Make sure Temporal server is running and worker is started!")
    print("  Start worker: python temporal-executor/run_executor.py worker")
    print()
    
    config = TemporalConfig(host="localhost", port=7233)
    executor = JourneyExecutor(config)
    
    try:
        await executor.connect()
        
        # Start workflow
        workflow_id = f"journey-{compiled.id}"
        handle = await executor.start_workflow(compiled_dict, workflow_id)
        print(f"✓ Started workflow: {workflow_id}")
        
        # Wait for result
        print("Waiting for workflow to complete...")
        result = await handle.result()
        
        print("\n" + "=" * 60)
        print("WORKFLOW EXECUTION RESULT")
        print("=" * 60)
        print(json.dumps(result, indent=2))
        print("=" * 60)
        
    except Exception as e:
        print(f"✗ Execution failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await executor.disconnect()


if __name__ == "__main__":
    asyncio.run(main())