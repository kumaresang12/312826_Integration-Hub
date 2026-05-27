"""HITL (Human-in-the-Loop) manager for approval workflow."""

import asyncio
from datetime import datetime
from typing import Optional
from ..models import A2ATask, TaskState, HITLDecision, HITLStep


class HITLManager:
    """Manages Human-in-the-Loop approval workflow."""
    
    def __init__(self):
        self.pending_approvals = {}  # task_id -> future
    
    async def wait_for_approval(
        self,
        task: A2ATask,
        timeout: int = 300,
    ) -> Optional[HITLDecision]:
        """
        Wait for user approval decision.
        
        This would be called in a real async workflow. For our standalone
        implementation, approvals come via POST /hitl/approve endpoint
        and are processed synchronously.
        
        Args:
            task: Task waiting for approval
            timeout: Timeout in seconds
            
        Returns:
            HITLDecision or None if timeout
        """
        # In production, this would use asyncio.wait_for with a future
        # For now, approval is handled via the /hitl/approve endpoint
        pass
    
    def handle_approval_signal(
        self,
        task: A2ATask,
        decision: str,
        comment: Optional[str] = None,
        decided_by: str = "user",
    ) -> A2ATask:
        """
        Process approval decision from user.
        
        Args:
            task: Task awaiting approval
            decision: "approved" | "rejected" | "request_changes"
            comment: Optional user comment
            decided_by: Who made the decision
            
        Returns:
            Updated task
        """
        if not task.hitlContext:
            # No HITL context - shouldn't happen
            task.add_state_transition(
                TaskState.FAILED,
                reason="No HITL context found for approval",
                triggered_by="system"
            )
            return task
        
        # Create decision record
        hitl_decision = HITLDecision(
            decision=decision,
            comment=comment,
            decidedBy=decided_by,
            timestamp=datetime.utcnow(),
        )
        
        # Update HITL context with decision
        task.hitlContext["decision"] = hitl_decision.model_dump()
        
        # Get current step
        step = task.hitlContext.get("step")
        iteration = task.hitlContext.get("iteration", 0)
        
        if decision == "approved":
            # Move to next step or complete
            if step == HITLStep.INCIDENT_NOT_FOUND.value:
                # User provided correct incident number - will retry retrieval
                task.add_state_transition(
                    TaskState.WORKING,
                    reason="Retrying incident retrieval with corrected number",
                    triggered_by=decided_by
                )
                task.add_message(
                    "user",
                    f"Approved: {comment or 'Proceeding with corrected incident number'}"
                )
            elif step == HITLStep.SUMMARY.value:
                # Approved summary - will proceed to resolution
                task.add_state_transition(
                    TaskState.WORKING,
                    reason="Summary approved, proceeding to resolution proposal",
                    triggered_by=decided_by
                )
                task.add_message(
                    "user",
                    f"✓ Approved: {comment or 'Summary looks good, proceed to resolution'}"
                )
            elif step == HITLStep.RESOLUTION.value:
                # Approved resolution - task complete
                task.add_state_transition(
                    TaskState.COMPLETED,
                    reason="Resolution approved by user",
                    triggered_by=decided_by
                )
                task.add_message(
                    "user",
                    f"✓ Approved: {comment or 'Resolution approved'}"
                )
                task.add_message(
                    "assistant",
                    "✅ Task completed successfully! Resolution proposal has been approved."
                )
        
        elif decision == "rejected":
            # User rejected - fail task
            task.add_state_transition(
                TaskState.FAILED,
                reason=f"Rejected by user at {step} step",
                triggered_by=decided_by
            )
            task.add_message(
                "user",
                f"✗ Rejected: {comment or 'Not approved'}"
            )
            task.add_message(
                "assistant",
                f"Task cancelled: {step} step rejected by user."
            )
        
        elif decision == "request_changes":
            # User requests changes - will retry same step
            if not comment:
                task.add_state_transition(
                    TaskState.FAILED,
                    reason="Request changes requires a comment",
                    triggered_by="system"
                )
                task.add_message(
                    "assistant",
                    "Error: Request Changes requires a comment explaining what needs to be changed."
                )
            else:
                # Increment iteration and mark for retry
                new_iteration = iteration + 1
                task.hitlContext["iteration"] = new_iteration
                task.hitlContext["previousFeedback"] = comment
                
                task.add_state_transition(
                    TaskState.WORKING,
                    reason=f"Changes requested, retrying {step} step (iteration {new_iteration})",
                    triggered_by=decided_by
                )
                task.add_message(
                    "user",
                    f"↻ Request Changes: {comment}"
                )
                task.add_message(
                    "assistant",
                    f"Addressing your feedback and regenerating {step}..."
                )
        
        return task
    
    def check_timeout(self, task: A2ATask) -> A2ATask:
        """
        Check if HITL approval has timed out.
        
        Args:
            task: Task to check
            
        Returns:
            Updated task (failed if timed out)
        """
        if not task.hitlContext or task.state != TaskState.INPUT_REQUIRED:
            return task
        
        # Check if we have a decision already
        if task.hitlContext.get("decision"):
            return task
        
        timeout = task.hitlContext.get("timeout", 300)
        step = task.hitlContext.get("step")
        
        # Calculate time since last state transition to INPUT_REQUIRED
        for transition in reversed(task.stateHistory):
            if transition.toState == TaskState.INPUT_REQUIRED.value:
                elapsed = (datetime.utcnow() - transition.timestamp).total_seconds()
                if elapsed > timeout:
                    # Timed out
                    task.add_state_transition(
                        TaskState.FAILED,
                        reason=f"HITL approval timeout ({timeout}s) at {step} step",
                        triggered_by="system"
                    )
                    task.add_message(
                        "assistant",
                        f"⏱️ Task timed out: No response received within {timeout} seconds."
                    )
                break
        
        return task
