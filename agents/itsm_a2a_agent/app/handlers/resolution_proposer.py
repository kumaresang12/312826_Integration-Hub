"""Resolution proposal handler - Step 3 with HITL Gate 2."""

from typing import Optional
from ..clients import ServiceNowClient, LLMClient
from ..models import A2ATask, TaskState, HITLContext, HITLStep
from ..config import settings


class ResolutionProposer:
    """Handles operational resolution proposal with HITL approval."""
    
    def __init__(self, servicenow_client: ServiceNowClient, llm_client: LLMClient):
        self.sn_client = servicenow_client
        self.llm_client = llm_client
    
    async def handle(self, task: A2ATask, iteration: int = 0, previous_feedback: Optional[str] = None) -> A2ATask:
        """
        Propose operational fix for incident.
        
        Flow:
        1. Search for similar resolved incidents
        2. Call LLM to generate resolution proposal
        3. Transition to INPUT_REQUIRED (HITL Gate 2)
        4. Wait for approval/rejection/request_changes
        5. On approval: Transition to COMPLETED
        """
        if not task.incidentData:
            task.add_state_transition(
                TaskState.FAILED,
                reason="No incident data available for resolution proposal",
                triggered_by="system"
            )
            return task
        
        task.add_state_transition(
            TaskState.WORKING,
            reason=f"Generating resolution proposal (iteration {iteration})",
            triggered_by="system"
        )
        
        # Set up logging callback
        def log_callback(method, endpoint, status_code, duration_ms, error):
            task.add_api_log(method, endpoint, status_code, duration_ms, error)
        
        self.sn_client.set_log_callback(log_callback)
        
        # Search for similar resolved incidents
        description = task.incidentData.get("description", "") or task.incidentData.get("short_description", "")
        similar_incidents = await self.sn_client.search_similar_incidents(description, limit=5)
        similar_incidents_data = [inc.model_dump() for inc in similar_incidents]
        
        # Generate resolution proposal using LLM
        resolution = await self.llm_client.propose_resolution(
            incident=task.incidentData,
            kb_articles=task.kbArticles,
            similar_incidents=similar_incidents_data,
            previous_feedback=previous_feedback,
        )
        
        # Build approval prompt
        similar_list = "\n".join([
            f"{i+1}. **{inc.get('number', 'N/A')}** - {inc.get('short_description', 'N/A')}"
            for i, inc in enumerate(similar_incidents_data[:3])
        ]) if similar_incidents_data else "No similar incidents found."
        
        iteration_note = f"\n\n_(Iteration {iteration + 1})_" if iteration > 0 else ""
        
        approval_message = f"""## Resolution Proposal

{resolution}

---

**Similar Resolved Incidents:**
{similar_list}
{iteration_note}

**Please review the resolution proposal and choose an action:**
- ✓ **Approve** - Accept resolution and complete task
- ✗ **Reject** - Reject proposal and end task
- ↻ **Request Changes** - Provide feedback for improvement"""
        
        task.add_message("assistant", approval_message)
        
        # Transition to INPUT_REQUIRED for HITL approval
        task.add_state_transition(
            TaskState.INPUT_REQUIRED,
            reason="Awaiting human approval for resolution proposal",
            triggered_by="system"
        )
        
        task.hitlContext = HITLContext(
            step=HITLStep.RESOLUTION,
            prompt="Review resolution proposal. Approve/Reject/Request Changes?",
            timeout=settings.hitl_resolution_timeout,
            iteration=iteration,
            previousFeedback=previous_feedback,
        ).model_dump()
        
        task.add_artifact(
            text=resolution,
            data={
                "incident": task.incidentData,
                "kb_articles": task.kbArticles,
                "similar_incidents": similar_incidents_data,
                "step": "resolution",
                "iteration": iteration,
            }
        )
        
        return task
