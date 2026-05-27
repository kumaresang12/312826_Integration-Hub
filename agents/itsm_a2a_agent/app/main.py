"""Main FastAPI application for ITSM A2A Agent using A2A SDK."""

import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Optional
from google.protobuf import json_format

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Import A2A SDK components
from a2a.types import (
    SendMessageRequest,
    SendMessageResponse,
    TaskStatus,
    Artifact,
    Part,
    Message,
    Role,
    TaskState as SDKTaskState,
)

from .config import settings
from .agent_card import build_agent_card, AGENT_CARD
from .models import A2ATask, TaskState, HITLStep
from .storage import task_store
from .clients import ServiceNowClient, LLMClient
from .handlers import (
    IncidentRetriever,
    IncidentSummarizer,
    ResolutionProposer,
    HITLManager,
)


def convert_task_state_to_sdk(state: TaskState) -> int:
    """Convert our TaskState enum to SDK TaskState enum value."""
    state_str = str(state).lower()
    if state_str == "submitted":
        return SDKTaskState.TASK_STATE_SUBMITTED
    elif state_str == "working":
        return SDKTaskState.TASK_STATE_WORKING
    elif state_str == "input-required":
        return SDKTaskState.TASK_STATE_INPUT_REQUIRED
    elif state_str == "completed":
        return SDKTaskState.TASK_STATE_COMPLETED
    elif state_str == "failed":
        return SDKTaskState.TASK_STATE_FAILED
    elif state_str == "cancelled":
        return SDKTaskState.TASK_STATE_CANCELED
    else:
        return SDKTaskState.TASK_STATE_UNSPECIFIED


def parse_send_message_request(params: Dict[str, Any]) -> SendMessageRequest:
    """
    Convert JSON params to SDK SendMessageRequest.
    Handles string role conversion to SDK Role enum.
    """
    # Extract message data
    message_data = params.get("message", {})
    task_id = params.get("taskId") or message_data.get("task_id", "")
    
    # Convert role string to SDK Role enum
    role_str = message_data.get("role", "user").lower()
    if role_str == "user":
        role = Role.ROLE_USER
    elif role_str == "agent":
        role = Role.ROLE_AGENT
    else:
        role = Role.ROLE_USER  # default
    
    # Convert parts
    parts = []
    for part_data in message_data.get("parts", []):
        part_type = part_data.get("type", "text")
        if part_type == "text" and "text" in part_data:
            parts.append(Part(text=part_data["text"]))
        elif "data" in part_data:
            # For data parts, we'd need proper handling
            parts.append(Part(text=str(part_data.get("data", ""))))
    
    # If no parts, create empty text part
    if not parts:
        parts.append(Part(text=""))
    
    # Build SDK message
    message = Message(
        role=role,
        parts=parts,
        task_id=task_id,
    )
    
    # Build and return SDK request
    return SendMessageRequest(
        message=message,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup/shutdown."""
    # Startup
    print("Starting ITSM A2A Agent...")
    task_store.start_auto_save()
    print(f"Loaded {len(task_store.list_tasks())} tasks from storage")
    
    yield
    
    # Shutdown
    print("Shutting down ITSM A2A Agent...")
    await task_store.stop_auto_save()
    print("Tasks saved successfully")


app = FastAPI(
    title=settings.agent_name,
    description="Standalone ITSM agent with A2A protocol and HITL workflow",
    version=settings.agent_version,
    lifespan=lifespan,
)

# CORS middleware for test UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize clients and handlers
sn_client = ServiceNowClient()
llm_client = LLMClient()
incident_retriever = IncidentRetriever(sn_client)
incident_summarizer = IncidentSummarizer(sn_client, llm_client)
resolution_proposer = ResolutionProposer(sn_client, llm_client)
hitl_manager = HITLManager()


@app.get("/.well-known/agent.json")
async def get_agent_card():
    """A2A Protocol: Agent card discovery endpoint (SDK-based)."""
    agent_card = build_agent_card()
    return agent_card.model_dump(by_alias=True, exclude_none=True)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.agent_version,
        "agent_id": settings.agent_id,
        "tasks_count": len(task_store.list_tasks()),
    }


@app.post("/a2a")
async def a2a_endpoint(request: Request):
    """
    A2A Protocol: Main message endpoint (JSON-RPC 2.0) using SDK.
    
    Handles:
    - message/send: New messages or task continuation
    - task/get: Query task status
    """
    try:
        body = await request.json()
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": "Parse error: Invalid JSON",
                }
            }
        )
    
    jsonrpc_id = body.get("id")
    method = body.get("method", "message/send")
    params = body.get("params", {})
    
    if method == "message/send":
        # Parse using SDK model with conversion helper
        try:
            sdk_request = parse_send_message_request(params)
            result = await handle_message_send_sdk(sdk_request, params)
        except Exception as e:
            import traceback
            traceback.print_exc()  # Log full traceback for debugging
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "id": jsonrpc_id,
                    "error": {
                        "code": -32602,
                        "message": f"Invalid params: {str(e)}",
                    }
                }
            )
        
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": jsonrpc_id,
            "result": result,
        })
    elif method == "task/get":
        task_id = params.get("taskId")
        if not task_id:
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "id": jsonrpc_id,
                    "error": {
                        "code": -32602,
                        "message": "Invalid params: taskId required",
                    }
                }
            )
        task = task_store.load_task(task_id)
        if not task:
            return JSONResponse(
                status_code=404,
                content={
                    "jsonrpc": "2.0",
                    "id": jsonrpc_id,
                    "error": {
                        "code": -32001,
                        "message": f"Task {task_id} not found",
                    }
                }
            )
        result = build_a2a_result_sdk(task)
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": jsonrpc_id,
            "result": result,
        })
    else:
        return JSONResponse(
            status_code=400,
            content={
                "jsonrpc": "2.0",
                "id": jsonrpc_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}",
                }
            }
        )


async def handle_message_send_sdk(sdk_request: SendMessageRequest, raw_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle message/send A2A method using SDK models.
    
    Flow:
    1. Extract message from SDK request
    2. Create or load task
    3. Route to appropriate handler based on task state
    4. Return A2A result using SDK models
    """
    try:
        message = sdk_request.message
        # Get task_id from message (SDK stores it there) or fallback to raw params
        task_id = message.task_id if message and message.task_id else raw_params.get("taskId", "")
        
        # Extract text from message parts (SDK format)
        message_text = ""
        if message and message.parts:
            for part in message.parts:
                if part.text:  # SDK Part has text field directly
                    message_text = part.text
                    break
        
        if not message_text:
            return build_a2a_result_sdk(None, error="No text content in message")
        
        # Load or create task
        if task_id:
            task = task_store.load_task(task_id)
            if not task:
                return build_a2a_result_sdk(None, error=f"Task {task_id} not found")
            # Add user message
            task.add_message("user", message_text)
        else:
            # Create new task
            task_id = str(uuid.uuid4())
            task = A2ATask(
                id=task_id,
                agentId=settings.agent_id,
                state=TaskState.SUBMITTED,
            )
            task.add_state_transition(TaskState.SUBMITTED, reason="Task created", triggered_by="user")
            task.add_message("user", message_text)
            task_store.save_task(task)
        
        # Route to appropriate handler based on state
        task = await route_task(task, message_text)
        
        # Save updated task
        task_store.save_task(task)
        
        # Build A2A response using SDK models
        return build_a2a_result_sdk(task)
    
    except Exception as e:
        # Log the full error to console for debugging
        import traceback
        print(f"\n{'='*80}")
        print(f"ERROR in handle_message_send_sdk:")
        print(f"{'='*80}")
        traceback.print_exc()
        print(f"{'='*80}\n")
        return build_a2a_result_sdk(None, error=str(e))


def build_a2a_result_sdk(task: Optional[A2ATask], error: Optional[str] = None) -> Dict[str, Any]:
    """Build A2A protocol result from task using SDK models."""
    if error:
        return {
            "state": "failed",
            "status": TaskStatus(
                state="failed",
                message=error
            ).model_dump(by_alias=True),
            "artifacts": []
        }
    
    if not task:
        return {
            "state": "failed",
            "status": TaskStatus(
                state="failed",
                message="Task not found"
            ).model_dump(by_alias=True),
            "artifacts": []
        }
    
    # Convert task artifacts to SDK format
    sdk_artifacts = []
    for artifact in task.artifacts:
        sdk_artifact = artifact.to_sdk_artifact()
        sdk_artifacts.append(json_format.MessageToDict(sdk_artifact, preserving_proto_field_name=False))
    
    # Build status using SDK model
    status = TaskStatus(
        state=convert_task_state_to_sdk(task.state),
        # message field expects Message object, not string - leave empty for now
    )
    
    return {
        "state": task.state,
        "taskId": task.id,
        "artifacts": sdk_artifacts,
        "status": json_format.MessageToDict(status, preserving_proto_field_name=False),
    }


async def route_task(task: A2ATask, message_text: str) -> A2ATask:
    """
    Route task to appropriate handler based on current state.
    
    Workflow:
    1. SUBMITTED -> Incident Retrieval
    2. WORKING (after retrieval) -> Incident Summarization
    3. INPUT_REQUIRED (summary) -> Wait for approval
    4. WORKING (after summary approval) -> Resolution Proposal
    5. INPUT_REQUIRED (resolution) -> Wait for approval
    6. WORKING (after resolution approval) -> COMPLETED
    """
    current_state = task.state
    hitl_context = task.hitlContext
    
    # Check for timeout if in INPUT_REQUIRED state
    if current_state == TaskState.INPUT_REQUIRED:
        task = hitl_manager.check_timeout(task)
        if task.state == TaskState.FAILED:
            return task
    
    # If SUBMITTED or WORKING without incident data, retrieve incident
    if current_state == TaskState.SUBMITTED or (current_state == TaskState.WORKING and not task.incidentData):
        task = await incident_retriever.handle(task, message_text)
        
        # If retrieval succeeded, proceed to summarization
        if task.state == TaskState.WORKING and task.incidentData:
            task = await incident_summarizer.handle(task)
        
        return task
    
    # If INPUT_REQUIRED with HITL context, check what step we're at
    if hitl_context:
        step = hitl_context.get("step")
        
        # Check if we have a decision from the approval endpoint
        decision = hitl_context.get("decision")
        if decision:
            decision_type = decision.get("decision")
            
            if step == HITLStep.INCIDENT_NOT_FOUND.value:
                # Retry incident retrieval with new number
                if decision_type == "approved":
                    task = await incident_retriever.handle(task, message_text)
                    if task.state == TaskState.WORKING and task.incidentData:
                        task = await incident_summarizer.handle(task)
            
            elif step == HITLStep.SUMMARY.value:
                if decision_type == "approved":
                    # Proceed to resolution proposal
                    task = await resolution_proposer.handle(task)
                elif decision_type == "request_changes":
                    # Retry summarization with feedback
                    iteration = hitl_context.get("iteration", 0)
                    feedback = hitl_context.get("previousFeedback")
                    task = await incident_summarizer.handle(task, iteration, feedback)
            
            elif step == HITLStep.RESOLUTION.value:
                if decision_type == "request_changes":
                    # Retry resolution proposal with feedback
                    iteration = hitl_context.get("iteration", 0)
                    feedback = hitl_context.get("previousFeedback")
                    task = await resolution_proposer.handle(task, iteration, feedback)
                # If approved, task is already COMPLETED by hitl_manager
    
    return task


def build_a2a_result(task: A2ATask) -> Dict[str, Any]:
    """Build A2A protocol result from task (legacy compatibility)."""
    return build_a2a_result_sdk(task)


def get_status_message(task: A2ATask) -> str:
    """Get human-readable status message for task."""
    state = task.state
    
    if state == TaskState.SUBMITTED:
        return "Task received and queued"
    elif state == TaskState.WORKING:
        if not task.incidentData:
            return "Retrieving incident from ServiceNow"
        elif task.hitlContext and task.hitlContext.get("step") == HITLStep.SUMMARY.value:
            return "Analyzing incident and generating summary"
        elif task.hitlContext and task.hitlContext.get("step") == HITLStep.RESOLUTION.value:
            return "Generating resolution proposal"
        else:
            return "Processing"
    elif state == TaskState.INPUT_REQUIRED:
        if task.hitlContext:
            step = task.hitlContext.get("step")
            if step == HITLStep.INCIDENT_NOT_FOUND.value:
                return "Awaiting correct incident number"
            elif step == HITLStep.SUMMARY.value:
                return "Awaiting approval for incident summary"
            elif step == HITLStep.RESOLUTION.value:
                return "Awaiting approval for resolution proposal"
        return "Awaiting human input"
    elif state == TaskState.COMPLETED:
        return "Task completed successfully"
    elif state == TaskState.FAILED:
        # Get last transition reason
        if task.stateHistory:
            return task.stateHistory[-1].reason or "Task failed"
        return "Task failed"
    elif state == TaskState.CANCELLED:
        return "Task cancelled by user"
    
    return "Unknown state"


@app.post("/hitl/approve")
async def hitl_approve(request: Request):
    """
    HITL approval endpoint.
    
    Body:
    {
        "taskId": "uuid",
        "decision": "approved" | "rejected" | "request_changes",
        "comment": "optional comment",
        "decidedBy": "user@example.com"
    }
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    task_id = body.get("taskId")
    decision = body.get("decision")
    comment = body.get("comment")
    decided_by = body.get("decidedBy", "user")
    
    if not task_id:
        raise HTTPException(status_code=400, detail="taskId is required")
    
    if decision not in ["approved", "rejected", "request_changes"]:
        raise HTTPException(
            status_code=400,
            detail="decision must be 'approved', 'rejected', or 'request_changes'"
        )
    
    if decision == "request_changes" and not comment:
        raise HTTPException(
            status_code=400,
            detail="comment is required for request_changes decision"
        )
    
    # Load task
    task = task_store.load_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    if task.state != TaskState.INPUT_REQUIRED:
        raise HTTPException(
            status_code=400,
            detail=f"Task is not awaiting approval (current state: {task.state})"
        )
    
    # Handle approval
    task = hitl_manager.handle_approval_signal(task, decision, comment, decided_by)
    
    # Continue workflow after approval
    task = await route_task(task, comment or "")
    
    # Save task
    task_store.save_task(task)
    
    return {
        "success": True,
        "taskId": task_id,
        "newState": task.state,
        "message": get_status_message(task),
    }


@app.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """Get full task details."""
    task = task_store.load_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    return task.model_dump(mode='json')


@app.get("/api/logs/{task_id}")
async def get_api_logs(task_id: str):
    """Get ServiceNow API logs for a task."""
    task = task_store.load_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    return {
        "taskId": task_id,
        "logs": [log.model_dump(mode='json') for log in task.apiLogs],
    }


@app.get("/tasks")
async def list_tasks():
    """List all tasks."""
    tasks = task_store.list_tasks()
    return {
        "count": len(tasks),
        "tasks": [
            {
                "id": task.id,
                "state": task.state,
                "incidentNumber": task.incidentNumber,
                "createdAt": task.createdAt.isoformat(),
                "updatedAt": task.updatedAt.isoformat(),
            }
            for task in tasks
        ]
    }


# Mount static files for test UI
try:
    app.mount("/test", StaticFiles(directory="test_ui", html=True), name="test_ui")
except RuntimeError:
    # test_ui directory doesn't exist yet
    pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.agent_port,
        reload=True,
    )
