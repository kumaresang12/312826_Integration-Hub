"""Incident summarization handler - Step 2 with HITL Gate 1."""

from typing import Optional
from ..clients import ServiceNowClient, LLMClient
from ..models import A2ATask, TaskState, HITLContext, HITLStep
from ..config import settings


class IncidentSummarizer:
    """Handles incident summarization with KB context and HITL approval."""
    
    def __init__(self, servicenow_client: ServiceNowClient, llm_client: LLMClient):
        self.sn_client = servicenow_client
        self.llm_client = llm_client
    
    async def handle(self, task: A2ATask, iteration: int = 0, previous_feedback: Optional[str] = None) -> A2ATask:
        """
        Summarize incident with KB articles.
        
        Flow:
        1. Fetch KB articles matching incident description
        2. Call LLM to generate summary
        3. Transition to INPUT_REQUIRED (HITL Gate 1)
        4. Wait for approval/rejection/request_changes
        """
        if not task.incidentData:
            task.add_state_transition(
                TaskState.FAILED,
                reason="No incident data available for summarization",
                triggered_by="system"
            )
            return task
        
        task.add_state_transition(
            TaskState.WORKING,
            reason=f"Summarizing incident (iteration {iteration})",
            triggered_by="system"
        )
        
        # Set up logging callback
        def log_callback(method, endpoint, status_code, duration_ms, error):
            task.add_api_log(method, endpoint, status_code, duration_ms, error)
        
        self.sn_client.set_log_callback(log_callback)
        
        # Fetch KB articles if not already fetched or if retrying
        if not task.kbArticles or iteration > 0:
            description = task.incidentData.get("description", "") or task.incidentData.get("short_description", "")
            
            if description:
                kb_articles = await self.sn_client.search_kb_articles(description, limit=3)
                task.kbArticles = [article.model_dump() for article in kb_articles]
        
        # Generate summary using LLM
        summary = await self.llm_client.summarize_incident(
            incident=task.incidentData,
            kb_articles=task.kbArticles,
            previous_feedback=previous_feedback,
        )
        
        # Build approval prompt
        kb_list = "\n".join([
            f"{i+1}. **{article.get('number', 'N/A')}** - {article.get('short_description', 'N/A')}"
            for i, article in enumerate(task.kbArticles)
        ]) if task.kbArticles else "No relevant KB articles found."
        
        iteration_note = f"\n\n_(Iteration {iteration + 1})_" if iteration > 0 else ""
        
        approval_message = f"""## Incident Summary

{summary}

---

**Relevant Knowledge Base Articles:**
{kb_list}
{iteration_note}

**Please review the summary above and choose an action:**
- ✓ **Approve** - Proceed to resolution proposal
- ✗ **Reject** - Cancel incident analysis
- ↻ **Request Changes** - Provide feedback for improvement"""
        
        task.add_message("assistant", approval_message)
        
        # Transition to INPUT_REQUIRED for HITL approval
        task.add_state_transition(
            TaskState.INPUT_REQUIRED,
            reason="Awaiting human approval for incident summary",
            triggered_by="system"
        )
        
        task.hitlContext = HITLContext(
            step=HITLStep.SUMMARY,
            prompt="Review incident summary. Approve/Reject/Request Changes?",
            timeout=settings.hitl_summary_timeout,
            iteration=iteration,
            previousFeedback=previous_feedback,
        ).model_dump()
        
        task.add_artifact(
            text=summary,
            data={
                "incident": task.incidentData,
                "kb_articles": task.kbArticles,
                "step": "summary",
                "iteration": iteration,
            }
        )
        
        return task
