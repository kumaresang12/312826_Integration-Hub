"""Standalone asynchronous medical medicine information agent."""

import asyncio
import logging
import os
from typing import Any, AsyncIterator

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, HttpUrl

logger = logging.getLogger(__name__)

app = FastAPI(title="Medical Medicine Agent", version="1.0.0")

_pending_approvals: dict[str, dict[str, Any]] = {}

HITL_GATES = (
    ("scope_review", "approval", 10, "Approve the educational medicine request scope."),
    ("contraindications_review", "text", 25, "Describe any contraindications the review should consider."),
    ("interactions_review", "text", 40, "List medicines or substances to check for interactions."),
    ("side_effects_review", "text", 55, "Enter side effects you want emphasized in the summary."),
    ("urgent_warnings_review", "approval", 70, "Approve the urgent warning-signs review."),
    ("final_response_review", "approval", 85, "Approve release of the final educational summary."),
)


class MedicalAgentRequest(BaseModel):
    query: str = Field(min_length=1)
    callback_url: HttpUrl
    workflow_id: str = Field(min_length=1)
    run_id: str | None = None
    step_id: str = Field(min_length=1)
    agent_id: str = Field(min_length=1)


class MedicalResumeRequest(BaseModel):
    workflow_id: str = Field(min_length=1)
    gate_id: str = Field(min_length=1)
    decision: str = Field(min_length=1)
    note: str | None = None
    user_input: str | None = None


async def _post_callback(
    client: httpx.AsyncClient,
    request: MedicalAgentRequest,
    payload: dict[str, Any],
) -> None:
    response = await client.post(
        str(request.callback_url),
        json={
            "workflow_id": request.workflow_id,
            "run_id": request.run_id,
            "step_id": request.step_id,
            "agent_id": request.agent_id,
            **payload,
        },
    )
    response.raise_for_status()


async def _await_hitl_approval(
    client: httpx.AsyncClient,
    request: MedicalAgentRequest,
    gate_id: str,
    progress: int,
    message: str,
) -> tuple[bool, str | None]:
    approval_event = asyncio.Event()
    pending = {
        "gate_id": gate_id,
        "event": approval_event,
        "decision": None,
        "note": None,
    }
    _pending_approvals[request.workflow_id] = pending
    try:
        await _post_callback(
            client,
            request,
            {
                "event_type": "hitl",
                "status": "processing",
                "progress": progress,
                "message": message,
                "data": {
                    "scenario": "medical_medicine_approval",
                    "gate_id": gate_id,
                    "approval_mode": "pre",
                    "plan_summary": message,
                    "steps": [gate_id.replace("_", " ").title()],
                    "timeout_hours": 24,
                },
            },
        )
        timeout_seconds = float(os.getenv("MEDICAL_HITL_TIMEOUT_SECONDS", "86400"))
        await asyncio.wait_for(approval_event.wait(), timeout=timeout_seconds)
    except TimeoutError:
        return False, "Approval timed out."
    finally:
        _pending_approvals.pop(request.workflow_id, None)

    decision = str(pending["decision"] or "").strip().lower()
    approved = decision in {"approve", "approved", "accept", "accepted", "yes", "resume"}
    return approved, pending["note"]


async def _await_hitl_text(
    client: httpx.AsyncClient,
    request: MedicalAgentRequest,
    gate_id: str,
    progress: int,
    message: str,
) -> tuple[bool, str | None]:
    input_event = asyncio.Event()
    pending = {
        "gate_id": gate_id,
        "event": input_event,
        "decision": None,
        "note": None,
        "user_input": None,
    }
    _pending_approvals[request.workflow_id] = pending
    try:
        await _post_callback(
            client,
            request,
            {
                "event_type": "hitl",
                "status": "processing",
                "progress": progress,
                "message": message,
                "data": {
                    "scenario": "medical_medicine_input",
                    "gate_id": gate_id,
                    "prompt": message,
                    "timeout_hours": 24,
                },
            },
        )
        timeout_seconds = float(os.getenv("MEDICAL_HITL_TIMEOUT_SECONDS", "86400"))
        await asyncio.wait_for(input_event.wait(), timeout=timeout_seconds)
    except TimeoutError:
        return False, "Text input timed out."
    finally:
        _pending_approvals.pop(request.workflow_id, None)

    user_input = str(pending["user_input"] or "").strip()
    return bool(user_input), user_input or pending["note"]


async def _yield_results(request: MedicalAgentRequest) -> AsyncIterator[dict[str, Any]]:
    delay_seconds = float(os.getenv("MEDICAL_AGENT_YIELD_DELAY_SECONDS", "1"))
    for progress, message in (
        (20, "Reviewing the medicine information request."),
        (30, "Checking safety considerations and common interactions."),
    ):
        await asyncio.sleep(delay_seconds)
        yield {
            "status": "processing",
            "progress": progress,
            "message": message,
        }

    await asyncio.sleep(delay_seconds)
    output = (
        f"Medicine information summary for: {request.query}\n\n"
        "This service provides general educational information only. Medicine "
        "choice, dosage, interactions, contraindications, and side effects must "
        "be reviewed with a licensed clinician or pharmacist who knows the "
        "patient's history. Seek urgent medical care for severe symptoms or a "
        "suspected serious reaction."
    )
    yield {
        "status": "completed",
        "progress": 100,
        "message": "Medical medicine information is ready.",
        "output": output,
        "output_data": {
            "response": output,
            "disclaimer": "General educational information; not medical advice.",
        },
    }


async def _run_and_callback(request: MedicalAgentRequest) -> None:
    timeout = httpx.Timeout(30.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        hitl_inputs: dict[str, str] = {}
        for gate_id, gate_type, progress, message in HITL_GATES:
            try:
                if gate_type == "text":
                    approved, note = await _await_hitl_text(
                        client, request, gate_id, progress, message
                    )
                    if approved and note:
                        hitl_inputs[gate_id] = note
                else:
                    approved, note = await _await_hitl_approval(
                        client, request, gate_id, progress, message
                    )
            except Exception:
                logger.exception(
                    "HITL callback failed for workflow=%s gate=%s",
                    request.workflow_id,
                    gate_id,
                )
                return
            if not approved:
                await _post_callback(
                    client,
                    request,
                    {
                        "event_type": "progress",
                        "status": "failed",
                        "progress": progress,
                        "message": note or f"Medical review rejected at {gate_id}.",
                        "output_data": {
                            "rejected_gate": gate_id,
                            "note": note,
                            "hitl_inputs": hitl_inputs,
                        },
                    },
                )
                return

        async for update in _yield_results(request):
            try:
                if update.get("status") == "completed":
                    update = {
                        **update,
                        "output_data": {
                            **(update.get("output_data") or {}),
                            "hitl_inputs": hitl_inputs,
                        },
                    }
                await _post_callback(
                    client,
                    request,
                    {"event_type": "progress", **update},
                )
            except Exception:
                logger.exception(
                    "Callback failed for workflow=%s progress=%s",
                    request.workflow_id,
                    update["progress"],
                )
                return


@app.post("/execute", status_code=status.HTTP_202_ACCEPTED)
async def execute(
    request: MedicalAgentRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, Any]:
    background_tasks.add_task(_run_and_callback, request)
    return {
        "status": "accepted",
        "workflow_id": request.workflow_id,
        "step_id": request.step_id,
    }


@app.post("/api/medical/resume", status_code=status.HTTP_202_ACCEPTED)
async def resume_medical_review(request: MedicalResumeRequest) -> dict[str, Any]:
    pending = _pending_approvals.get(request.workflow_id)
    if not pending:
        raise HTTPException(status_code=404, detail="No medical approval is pending.")
    if pending["gate_id"] != request.gate_id:
        raise HTTPException(
            status_code=409,
            detail=f"Expected gate {pending['gate_id']}, received {request.gate_id}.",
        )
    pending["decision"] = request.decision
    pending["note"] = request.note
    pending["user_input"] = request.user_input
    pending["event"].set()
    return {
        "accepted": True,
        "workflow_id": request.workflow_id,
        "gate_id": request.gate_id,
        "decision": request.decision,
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}