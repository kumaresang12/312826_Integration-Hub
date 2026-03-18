"""
Gateway - Request Routing and Coordination
Routes connector requests through OPA policy check and Auth Shim.
"""
from typing import Dict, Any, Optional

from audit import audit_service, AuditEventType
from policy import opa_engine, PolicyDecision
from shim import auth_shim
from connectors import salesforce_connector, servicenow_connector, zendesk_connector


class ConnectorGateway:
    """
    Connector Gateway implementing the Hub-006 pattern.
    
    Flow:
    1. Receive request from Hub
    2. Check OPA policy (deny-by-default)
    3. Route to Auth Shim for token exchange
    4. Invoke connector
    5. Filter response through Auth Shim
    6. Return to Hub with audit trail
    """
    
    def __init__(self):
        self.connectors = {
            "salesforce": salesforce_connector,
            "servicenow": servicenow_connector,
            "zendesk": zendesk_connector,
        }
    
    def invoke_connector(
        self,
        tenant_id: str,
        region: str,
        connector_id: str,
        operation: str,
        payload: Dict[str, Any],
        trace_id: str,
        run_id: str,
        user_id: Optional[str] = None,
        classification: str = "confidential"
    ) -> Dict[str, Any]:
        """
        Invoke connector through gateway with full governance.
        
        This implements the complete flow:
        Hub → Gateway → OPA → Shim → Connector → Filter → Hub
        
        Args:
            tenant_id: Tenant making request
            region: Region for execution
            connector_id: Connector to invoke
            operation: Operation to perform
            payload: Request payload
            trace_id: Distributed trace ID
            run_id: Run identifier from Hub
            user_id: User making request
            classification: Data classification level
        
        Returns:
            Gateway response with filtered data and metadata
        """
        # Audit gateway request
        audit_service.emit(
            event_type=AuditEventType.GATEWAY_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="gateway",
            action="connector.invoke",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "run_id": run_id,
                "classification": classification,
            },
            user_id=user_id,
            connector_id=connector_id,
            operation=operation
        )
        
        # Step 1: Check residency
        residency_check = opa_engine.check_residency(
            tenant_id=tenant_id,
            tenant_region=region,
            execution_region=region  # In real system, this might differ
        )
        
        audit_service.emit(
            event_type=AuditEventType.RESIDENCY_CHECK,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="gateway",
            action="policy.check_residency",
            metadata={
                "decision": residency_check["decision"],
                "policy_decision_id": residency_check["policy_decision_id"],
            },
            status=residency_check["decision"]
        )
        
        if residency_check["decision"] == PolicyDecision.DENY.value:
            # Emit denial event
            audit_service.emit(
                event_type=AuditEventType.RESIDENCY_DENIED,
                tenant_id=tenant_id,
                region=region,
                trace_id=trace_id,
                component="gateway",
                action="policy.residency_denied",
                metadata=residency_check,
                status="denied",
                reason=residency_check["reason"]
            )
            
            return {
                "success": False,
                "error": "residency_violation",
                "details": residency_check["details"],
                "policy_decision_id": residency_check["policy_decision_id"],
                "trace_id": trace_id,
            }
        
        # Step 2: Check OPA policy (deny-by-default)
        policy_decision = opa_engine.check_policy(
            tenant_id=tenant_id,
            region=region,
            connector_id=connector_id,
            operation=operation,
            classification=classification,
            user_id=user_id
        )
        
        # Audit policy check
        audit_service.emit(
            event_type=AuditEventType.POLICY_CHECK,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="gateway",
            action="policy.check",
            metadata={
                "decision": policy_decision["decision"],
                "reason": policy_decision["reason"],
                "policy_decision_id": policy_decision["policy_decision_id"],
            },
            user_id=user_id,
            connector_id=connector_id,
            operation=operation,
            status=policy_decision["decision"]
        )
        
        # If denied, stop here
        if policy_decision["decision"] == PolicyDecision.DENY.value:
            # Emit denial event
            audit_service.emit(
                event_type=AuditEventType.POLICY_DENIED,
                tenant_id=tenant_id,
                region=region,
                trace_id=trace_id,
                component="gateway",
                action="policy.denied",
                metadata=policy_decision,
                user_id=user_id,
                connector_id=connector_id,
                operation=operation,
                status="denied",
                reason=policy_decision["reason"]
            )
            
            return {
                "success": False,
                "error": "policy_denied",
                "reason": policy_decision["reason"],
                "details": policy_decision["details"],
                "policy_decision_id": policy_decision["policy_decision_id"],
                "trace_id": trace_id,
            }
        
        # Step 3: Route through Auth Shim for token exchange
        try:
            prepared_request = auth_shim.prepare_connector_request(
                tenant_id=tenant_id,
                region=region,
                connector_id=connector_id,
                operation=operation,
                payload=payload,
                trace_id=trace_id,
                run_id=run_id
            )
        except Exception as e:
            audit_service.emit(
                event_type=AuditEventType.GATEWAY_RESPONSE,
                tenant_id=tenant_id,
                region=region,
                trace_id=trace_id,
                component="gateway",
                action="connector.invoke.failed",
                metadata={
                    "error": str(e),
                    "stage": "shim_preparation",
                },
                connector_id=connector_id,
                operation=operation,
                status="failed",
                reason=str(e)
            )
            
            return {
                "success": False,
                "error": "shim_preparation_failed",
                "details": str(e),
                "trace_id": trace_id,
            }
        
        # Step 4: Invoke connector
        connector = self.connectors.get(connector_id)
        
        if not connector:
            return {
                "success": False,
                "error": "connector_not_found",
                "details": f"Connector '{connector_id}' not registered",
                "trace_id": trace_id,
            }
        
        try:
            raw_response = connector.invoke(
                operation=prepared_request["operation"],
                payload=prepared_request["payload"],
                auth=prepared_request["auth"],
                metadata=prepared_request["metadata"]
            )
        except Exception as e:
            audit_service.emit(
                event_type=AuditEventType.GATEWAY_RESPONSE,
                tenant_id=tenant_id,
                region=region,
                trace_id=trace_id,
                component="gateway",
                action="connector.invoke.failed",
                metadata={
                    "error": str(e),
                    "stage": "connector_invocation",
                },
                connector_id=connector_id,
                operation=operation,
                status="failed",
                reason=str(e)
            )
            
            return {
                "success": False,
                "error": "connector_invocation_failed",
                "details": str(e),
                "trace_id": trace_id,
            }
        
        # Step 5: Filter response through Auth Shim
        filtered_response = auth_shim.filter_connector_response(
            response_data=raw_response,
            tenant_id=tenant_id,
            region=region,
            connector_id=connector_id,
            operation=operation,
            trace_id=trace_id
        )
        
        # Step 6: Audit gateway response
        audit_service.emit(
            event_type=AuditEventType.GATEWAY_RESPONSE,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="gateway",
            action="connector.invoke.success",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "filtered": True,
                "redaction_count": filtered_response["redaction_summary"]["redaction_count"],
                "policy_decision_id": policy_decision["policy_decision_id"],
            },
            connector_id=connector_id,
            operation=operation,
            status="success"
        )
        
        # Return to Hub
        return {
            "success": True,
            "connector_id": connector_id,
            "operation": operation,
            "filtered_data": filtered_response["filtered_data"],
            "redaction_summary": filtered_response["redaction_summary"],
            "metadata": {
                "trace_id": trace_id,
                "run_id": run_id,
                "policy_decision_id": policy_decision["policy_decision_id"],
                "filtered": True,
            }
        }


# Global gateway instance
gateway = ConnectorGateway()
