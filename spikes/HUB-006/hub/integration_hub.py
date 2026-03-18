"""
Integration Hub - Workflow Orchestrator
Orchestrates durable workflows and invokes connectors through the Gateway.
"""
import uuid
from typing import Dict, Any, Optional
from datetime import datetime

from audit import audit_service, AuditEventType
from gateway import gateway


class IntegrationHub:
    """
    Integration Hub orchestrating workflow execution.
    
    In this POC, Hub initiates connector calls and receives filtered responses.
    """
    
    def __init__(self):
        self.runs = {}
    
    def create_run(
        self,
        tenant_id: str,
        region: str,
        workflow_id: str,
        user_id: Optional[str] = None
    ) -> str:
        """Create a new workflow run"""
        run_id = f"run-{uuid.uuid4()}"
        trace_id = f"trace-{uuid.uuid4()}"
        
        self.runs[run_id] = {
            "run_id": run_id,
            "trace_id": trace_id,
            "tenant_id": tenant_id,
            "region": region,
            "workflow_id": workflow_id,
            "user_id": user_id,
            "status": "created",
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
        
        return run_id
    
    def execute_connector_step(
        self,
        run_id: str,
        connector_id: str,
        operation: str,
        payload: Dict[str, Any],
        classification: str = "confidential"
    ) -> Dict[str, Any]:
        """
        Execute a connector step in a workflow.
        
        This demonstrates the Hub → Gateway flow.
        
        Args:
            run_id: Workflow run identifier
            connector_id: Connector to invoke
            operation: Operation to perform
            payload: Request payload
            classification: Data classification
        
        Returns:
            Step execution result
        """
        run = self.runs.get(run_id)
        
        if not run:
            return {
                "success": False,
                "error": "run_not_found",
                "details": f"Run {run_id} not found"
            }
        
        tenant_id = run["tenant_id"]
        region = run["region"]
        trace_id = run["trace_id"]
        user_id = run.get("user_id")
        
        # Audit Hub request
        audit_service.emit(
            event_type=AuditEventType.HUB_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="hub",
            action="connector_step.execute",
            metadata={
                "run_id": run_id,
                "connector_id": connector_id,
                "operation": operation,
                "classification": classification,
            },
            user_id=user_id,
            connector_id=connector_id,
            operation=operation
        )
        
        # Invoke through Gateway
        try:
            result = gateway.invoke_connector(
                tenant_id=tenant_id,
                region=region,
                connector_id=connector_id,
                operation=operation,
                payload=payload,
                trace_id=trace_id,
                run_id=run_id,
                user_id=user_id,
                classification=classification
            )
            
            status = "success" if result.get("success") else "failed"
            
        except Exception as e:
            result = {
                "success": False,
                "error": "gateway_invocation_failed",
                "details": str(e)
            }
            status = "failed"
        
        # Audit Hub response
        audit_service.emit(
            event_type=AuditEventType.HUB_RESPONSE,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="hub",
            action="connector_step.completed",
            metadata={
                "run_id": run_id,
                "connector_id": connector_id,
                "operation": operation,
                "success": result.get("success", False),
                "filtered": result.get("metadata", {}).get("filtered", False),
            },
            user_id=user_id,
            connector_id=connector_id,
            operation=operation,
            status=status
        )
        
        return result


# Global hub instance
hub = IntegrationHub()
