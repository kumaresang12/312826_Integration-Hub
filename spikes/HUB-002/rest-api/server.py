"""
REST API Server for Journey Management
Replicates MCP tools as REST endpoints for latency comparison.
"""

import argparse
import asyncio
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import ValidationError

# Import shared components from mcp-server
import sys
from pathlib import Path

# Add parent directory to path to import from mcp-server
sys.path.insert(0, str(Path(__file__).parent.parent / "mcp-server"))

from schemas import (
    JourneyDefinition,
    CompileResponse,
    RunResponse,
    StatusResponse,
    RunStatus,
)
from session_manager import session_manager
from pydantic import BaseModel


# Request models for REST API
class RunJourneyRequest(BaseModel):
    """Request model for journey.run endpoint."""
    journeyId: str
    sessionId: Optional[str] = None

# Initialize FastAPI app
app = FastAPI(
    title="Journey REST API",
    description="REST API endpoints for journey management (for latency comparison with MCP)",
    version="1.0.0"
)


@app.post("/api/journey/compile", response_model=CompileResponse)
async def compile_journey(journey: JourneyDefinition) -> CompileResponse:
    """
    Compile and validate a journey definition.
    Equivalent to MCP tool: journey.compile
    
    Returns a journeyId that can be used with /api/journey/run
    """
    try:
        # Validate the journey definition (Pydantic already validates structure)
        journey_id = session_manager.create_journey(journey)
        
        return CompileResponse(
            journeyId=journey_id,
            status="compiled",
            message=f"Journey '{journey.name}' compiled successfully with {len(journey.steps)} steps",
            stepCount=len(journey.steps)
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Validation error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compile journey: {str(e)}")


async def execute_journey_background(journey_id: str, run_id: str, session_id: Optional[str] = None):
    """
    Background task to execute a journey.
    This runs asynchronously after the run endpoint returns.
    """
    try:
        # Verify journey exists
        journey = session_manager.get_journey(journey_id)
        if not journey:
            session_manager.update_run_status(
                run_id,
                RunStatus.FAILED,
                error=f"Journey {journey_id} not found"
            )
            return
        
        total_steps = len(journey.steps)
        
        # Update to running
        session_manager.update_run_status(run_id, RunStatus.RUNNING, progress=0.0)
        print(f"[REST API] Progress: 0.0% - Run {run_id} started", flush=True)
        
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
                progress_msg = f"Running {step.id}: {step.name} ({idx - 1}/{total_steps} done)"
                print(f"[REST API] Progress: {progress:.1f}% - {progress_msg}", flush=True)
                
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
                    print(f"[REST API] Progress: {progress:.1f}% - ERROR: {error_msg}", flush=True)
                    return
                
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
                progress_msg = f"Completed {step.id}: {step.name} ({idx}/{total_steps} done)"
                print(f"[REST API] Progress: {progress:.1f}% - {progress_msg}", flush=True)
            
            # All steps completed successfully
            session_manager.update_run_status(
                run_id,
                RunStatus.COMPLETED,
                progress=100.0,
                completed_steps=total_steps
            )
            print(f"[REST API] Progress: 100.0% - Run {run_id} completed", flush=True)
        
        except Exception as e:
            error_msg = f"Journey execution failed: {str(e)}"
            session_manager.update_run_status(
                run_id,
                RunStatus.FAILED,
                error=error_msg
            )
            print(f"[REST API] ERROR: {error_msg}", flush=True)
    
    except Exception as e:
        error_msg = f"Failed to start journey execution: {str(e)}"
        session_manager.update_run_status(
            run_id,
            RunStatus.FAILED,
            error=error_msg
        )
        print(f"[REST API] ERROR: {error_msg}", flush=True)


@app.post("/api/journey/run", response_model=RunResponse)
async def run_journey(
    request: RunJourneyRequest,
    background_tasks: BackgroundTasks = BackgroundTasks(),
) -> RunResponse:
    """
    Execute a journey. Starts execution in background and returns immediately.
    Equivalent to MCP tool: journey.run
    
    Use /api/journey/status/{runId} to check progress.
    """
    try:
        # Extract parameters from request body
        journeyId = request.journeyId
        sessionId = request.sessionId
        
        # Verify journey exists
        journey = session_manager.get_journey(journeyId)
        if not journey:
            raise HTTPException(
                status_code=404,
                detail=f"Journey {journeyId} not found. Please compile the journey first."
            )
        
        # Create a new run
        run_id = session_manager.create_run(journeyId, sessionId)
        
        # Start execution in background
        background_tasks.add_task(execute_journey_background, journeyId, run_id, sessionId)
        
        return RunResponse(
            runId=run_id,
            journeyId=journeyId,
            status=RunStatus.PENDING,
            message="Journey execution started",
            sessionId=sessionId,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start journey execution: {str(e)}")


@app.get("/api/journey/status/{runId}", response_model=StatusResponse)
async def get_journey_status(runId: str) -> StatusResponse:
    """
    Get the current status of a journey run.
    Equivalent to MCP tool: journey.status
    
    Returns status, progress percentage, current step, and error information if failed.
    """
    status_response = session_manager.get_status_response(runId)
    if not status_response:
        raise HTTPException(status_code=404, detail=f"Run {runId} not found")
    return status_response


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "journey-rest-api"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Journey REST API",
        "version": "1.0.0",
        "endpoints": {
            "compile": "POST /api/journey/compile",
            "run": "POST /api/journey/run",
            "status": "GET /api/journey/status/{runId}",
            "health": "GET /health"
        },
        "description": "REST API for journey management - for latency comparison with MCP"
    }


if __name__ == "__main__":
    import uvicorn
    
    parser = argparse.ArgumentParser(description="Run Journey REST API Server")
    parser.add_argument("--port", type=int, default=8127, help="Server port (default: 8127)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host (default: 0.0.0.0)")
    args = parser.parse_args()
    
    print(f"Starting Journey REST API server on {args.host}:{args.port}")
    print(f"Server will be available at http://localhost:{args.port}")
    print(f"API documentation at http://localhost:{args.port}/docs")
    
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
    )
