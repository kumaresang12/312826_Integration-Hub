"""
Minimal Journey MCP Server
Implements journey.compile, journey.run, and journey.status tools with progress streaming.
"""

import argparse
import asyncio
from typing import Optional

from fastmcp import FastMCP, Context
from fastmcp.dependencies import CurrentContext
from pydantic import Field

from schemas import (
    JourneyDefinition,
    CompileResponse,
    RunResponse,
    StatusResponse,
    RunStatus,
)
from session_manager import session_manager


# Initialize FastMCP server
mcp = FastMCP(
    name="journey-mcp-server",
)


@mcp.tool(
    name="journey.compile",
    description="Compile and validate a journey definition. Returns a journeyId that can be used with journey.run.",
    output_schema=CompileResponse.model_json_schema()
)
async def journey_compile(
    journey: JourneyDefinition = Field(..., description="Journey definition with steps")
) -> CompileResponse:
    """Compile a journey definition and return a journeyId."""
    try:
        # Validate the journey definition (Pydantic already validates structure)
        journey_id = session_manager.create_journey(journey)
        
        return CompileResponse(
            journeyId=journey_id,
            status="compiled",
            message=f"Journey '{journey.name}' compiled successfully with {len(journey.steps)} steps",
            stepCount=len(journey.steps)
        )
    except Exception as e:
        raise ValueError(f"Failed to compile journey: {str(e)}")


@mcp.tool(
    name="journey.run",
    description="Execute a journey. Streams progress updates via MCP progress notifications and returns a final RunResponse.",
    output_schema=RunResponse.model_json_schema(),
    exclude_args=["ctx"],
)
async def journey_run(
    journeyId: str,
    ctx: Context = CurrentContext(),  # injected by FastMCP via dependency injection; excluded from tool args
    sessionId: Optional[str] = None,
):
    """
    Execute a journey and stream progress using MCP's progress protocol.

    Progress is emitted via `ctx.report_progress(...)` while the tool call is in-flight.
    The final tool result is returned as a RunResponse.
    """
    try:

        # Verify journey exists
        journey = session_manager.get_journey(journeyId)
        if not journey:
            raise ValueError(f"Journey {journeyId} not found. Please compile the journey first.")
        
        # Create a new run
        run_id = session_manager.create_run(journeyId, sessionId)
        total_steps = len(journey.steps)

        # Update to running
        session_manager.update_run_status(run_id, RunStatus.RUNNING, progress=0.0)
        
        # Report initial progress (following context_server.py pattern)
        await ctx.info(f"Starting journey execution: Run {run_id}")
        await ctx.report_progress(progress=0.0, total=100.0, message=f"Run {run_id} started")
        print(f"[SERVER] Progress: 0.0% - Run {run_id} started", flush=True)
        
        try:
            for idx, step in enumerate(journey.steps, start=1):
                # Update current step (before execution)
                progress = (idx - 1) / total_steps * 100.0
                session_manager.update_run_status(
                    run_id,
                    RunStatus.RUNNING,
                    progress=progress,
                    current_step=step.id,
                    current_step_name=step.name,
                    completed_steps=idx - 1
                )
                # Report progress (following context_server.py pattern)
                progress_msg = f"Running {step.id}: {step.name} ({idx - 1}/{total_steps} done)"
                await ctx.report_progress(progress=progress, total=100.0, message=progress_msg)
                await ctx.debug(f"Starting step {step.id}: {step.name}")
                print(f"[SERVER] Progress: {progress:.1f}% - {progress_msg}", flush=True)
                
                # Simulate step execution with delay
                step_delay = 1.0  # 1 second per step (configurable)
                if step.config and "delay" in step.config:
                    step_delay = float(step.config["delay"])
                
                await asyncio.sleep(step_delay)
                
                # Simulate failures for testing
                should_fail = False
                if step.config and "fail" in step.config:
                    should_fail = bool(step.config["fail"])
                
                if should_fail:
                    error_msg = f"Step {step.id} ({step.name}) failed: Simulated error"
                    session_manager.update_run_status(
                        run_id,
                        RunStatus.FAILED,
                        progress=progress,
                        current_step=step.id,
                        current_step_name=step.name,
                        completed_steps=idx - 1,
                        error=error_msg
                    )
                    await ctx.error(error_msg)
                    await ctx.report_progress(progress=progress, total=100.0, message=error_msg)
                    print(f"[SERVER] Progress: {progress:.1f}% - ERROR: {error_msg}", flush=True)

                    return RunResponse(
                        runId=run_id,
                        journeyId=journeyId,
                        status=RunStatus.FAILED,
                        message=error_msg,
                        sessionId=sessionId,
                    )
                
                # Mark step as completed
                progress = idx / total_steps * 100.0
                session_manager.update_run_status(
                    run_id,
                    RunStatus.RUNNING,
                    progress=progress,
                    current_step=step.id,
                    current_step_name=step.name,
                    completed_steps=idx
                )
                # Report progress (following context_server.py pattern)
                progress_msg = f"Completed {step.id}: {step.name} ({idx}/{total_steps} done)"
                await ctx.report_progress(progress=progress, total=100.0, message=progress_msg)
                await ctx.debug(f"Completed step {step.id}: {step.name}")
                print(f"[SERVER] Progress: {progress:.1f}% - {progress_msg}", flush=True)
            
            # All steps completed successfully
            session_manager.update_run_status(
                run_id,
                RunStatus.COMPLETED,
                progress=100.0,
                completed_steps=total_steps
            )
            await ctx.info(f"Journey execution completed: Run {run_id}")
            await ctx.report_progress(progress=100.0, total=100.0, message=f"Run {run_id} completed")
            print(f"[SERVER] Progress: 100.0% - Run {run_id} completed", flush=True)

            return RunResponse(
                runId=run_id,
                journeyId=journeyId,
                status=RunStatus.COMPLETED,
                message="Journey execution completed",
                sessionId=sessionId,
            )
        
        except Exception as e:
            error_msg = f"Journey execution failed: {str(e)}"
            session_manager.update_run_status(
                run_id,
                RunStatus.FAILED,
                error=error_msg
            )
            run_data = session_manager.get_run(run_id) or {}
            await ctx.error(error_msg)
            await ctx.report_progress(progress=run_data.get("progress", 0.0), total=100.0, message=error_msg)
            print(f"[SERVER] Progress: {run_data.get('progress', 0.0):.1f}% - ERROR: {error_msg}", flush=True)

            return RunResponse(
                runId=run_id,
                journeyId=journeyId,
                status=RunStatus.FAILED,
                message=error_msg,
                sessionId=sessionId,
            )
    
    except ValueError as e:
        raise
    except Exception as e:
        # Preserve original exception type and message for better debugging
        import traceback
        error_details = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        raise ValueError(f"Failed to start journey execution: {error_details}") from e


@mcp.tool(
    name="journey.status",
    description="Get the current status of a journey run. Returns status, progress percentage, current step, and error information if failed.",
    output_schema=StatusResponse.model_json_schema()
)
async def journey_status(
    runId: str = Field(..., description="Run identifier from journey.run")
) -> StatusResponse:
    """Get the status of a journey run."""
    status_response = session_manager.get_status_response(runId)
    if not status_response:
        raise ValueError(f"Run {runId} not found")
    return status_response

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Journey MCP Server")
    parser.add_argument("--port", type=int, default=8126, help="Server port (default: 8126)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host (default: 0.0.0.0)")
    args = parser.parse_args()
    
    print(f"Starting Journey MCP server on {args.host}:{args.port}")
    print(f"Server will be available at http://localhost:{args.port}/mcp")
    
    # Run using FastMCP's built-in HTTP server (HTTP transport)
    # Matching the exact configuration from context_demo/context_server.py
    # This configuration should support progress notifications via ctx.report_progress()
    mcp.run(
        transport="http",
        host=args.host,
        port=args.port,
    )
