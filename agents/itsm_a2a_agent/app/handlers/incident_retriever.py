"""Incident retrieval handler - Step 1."""

import re
from typing import Optional
from ..clients import ServiceNowClient, IncidentNotFoundError
from ..models import A2ATask, TaskState, HITLContext, HITLStep
from ..config import settings


class IncidentRetriever:
    """Handles incident retrieval from ServiceNow."""
    
    def __init__(self, servicenow_client: ServiceNowClient):
        self.sn_client = servicenow_client
    
    def extract_incident_number(self, text: str) -> Optional[str]:
        """Extract incident number from text (e.g., INC0010001)."""
        # Pattern: INC followed by digits
        pattern = r'\b(INC\d{7,})\b'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        return None
    
    async def handle(self, task: A2ATask, message_text: str) -> A2ATask:
        """
        Retrieve incident from ServiceNow.
        
        Flow:
        1. Extract incident number from message
        2. Call ServiceNow API
        3. On 404: Transition to INPUT_REQUIRED (60s timeout)
        4. On success: Store incident data, transition to WORKING
        """
        # Check if we're recovering from incident_not_found
        if (task.hitlContext and 
            task.hitlContext.get("step") == HITLStep.INCIDENT_NOT_FOUND.value and
            task.hitlContext.get("decision")):
            
            decision = task.hitlContext["decision"]
            if decision.get("decision") == "approved":
                # User provided new incident number
                incident_number = self.extract_incident_number(decision.get("comment", ""))
                if not incident_number:
                    task.add_state_transition(
                        TaskState.FAILED,
                        reason="No valid incident number provided",
                        triggered_by="system"
                    )
                    task.add_message(
                        "assistant",
                        "Failed: No valid incident number found in your response."
                    )
                    return task
            elif decision.get("decision") == "rejected":
                task.add_state_transition(
                    TaskState.CANCELLED,
                    reason="User cancelled incident retrieval",
                    triggered_by="user"
                )
                task.add_message(
                    "assistant",
                    "Incident retrieval cancelled by user."
                )
                return task
        else:
            # First attempt - extract from original message
            incident_number = task.incidentNumber or self.extract_incident_number(message_text)
        
        if not incident_number:
            task.add_state_transition(
                TaskState.FAILED,
                reason="No incident number found in message",
                triggered_by="system"
            )
            task.add_message(
                "assistant",
                "I couldn't find an incident number in your message. Please provide an incident number (e.g., INC0010001)."
            )
            return task
        
        task.incidentNumber = incident_number
        task.add_state_transition(TaskState.WORKING, reason=f"Retrieving incident {incident_number}")
        
        # Set up logging callback
        def log_callback(method, endpoint, status_code, duration_ms, error):
            task.add_api_log(method, endpoint, status_code, duration_ms, error)
        
        self.sn_client.set_log_callback(log_callback)
        
        try:
            # Fetch incident from ServiceNow
            incident = await self.sn_client.get_incident(incident_number)
            
            # Store incident data
            task.incidentData = incident.model_dump()
            
            # Add success message
            task.add_message(
                "assistant",
                f"Successfully retrieved incident {incident_number}:\n\n"
                f"**Priority:** {incident.priority}\n"
                f"**State:** {incident.state}\n"
                f"**Description:** {incident.short_description}\n\n"
                f"Proceeding to analyze incident..."
            )
            
            task.add_artifact(
                text=f"Retrieved incident {incident_number}",
                data={"incident": task.incidentData}
            )
            
            task.updatedAt = task.updatedAt  # Trigger update
            return task
            
        except IncidentNotFoundError as e:
            # Incident not found - ask user for correct number (60s timeout)
            task.add_state_transition(
                TaskState.INPUT_REQUIRED,
                reason=f"Incident {incident_number} not found",
                triggered_by="system"
            )
            
            task.hitlContext = HITLContext(
                step=HITLStep.INCIDENT_NOT_FOUND,
                prompt=f"Incident {incident_number} not found in ServiceNow. Please provide the correct incident number or type 'cancel' to abort.",
                timeout=settings.hitl_incident_not_found_timeout,
                iteration=0,
            ).model_dump()
            
            task.add_message(
                "assistant",
                f"❌ Incident {incident_number} not found.\n\n"
                f"Please provide the correct incident number (e.g., INC0010001) or type 'cancel' to abort.\n\n"
                f"Waiting for your response (timeout: {settings.hitl_incident_not_found_timeout}s)..."
            )
            
            return task
            
        except Exception as e:
            task.add_state_transition(
                TaskState.FAILED,
                reason=f"Error retrieving incident: {str(e)}",
                triggered_by="system"
            )
            task.add_message(
                "assistant",
                f"Failed to retrieve incident {incident_number}: {str(e)}"
            )
            return task
