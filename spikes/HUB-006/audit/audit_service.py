"""
Audit Service - Boundary Event Logging
Emits and stores audit events at each system boundary
"""
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum


class AuditEventType(Enum):
    """Audit event types for different boundaries"""
    HUB_REQUEST = "hub.request"
    HUB_RESPONSE = "hub.response"
    GATEWAY_REQUEST = "gateway.request"
    GATEWAY_RESPONSE = "gateway.response"
    POLICY_CHECK = "policy.check"
    POLICY_DENIED = "policy.denied"
    POLICY_EVALUATION = "policy.evaluation"  # Threat validation
    SHIM_TOKEN_EXCHANGE = "shim.token.exchange"
    SHIM_REQUEST = "shim.request"
    SHIM_RESPONSE = "shim.response"
    SHIM_FILTER_APPLIED = "shim.filter.applied"
    CONNECTOR_REQUEST = "connector.request"
    CONNECTOR_RESPONSE = "connector.response"
    SECRET_ACCESS = "secret.access"
    RESIDENCY_CHECK = "residency.check"
    RESIDENCY_DENIED = "residency.denied"


class AuditService:
    """
    Centralized audit service that captures events at each boundary.
    In production, this would send to a durable audit sink.
    """
    
    def __init__(self):
        self.events: List[Dict[str, Any]] = []
        self.event_counts: Dict[str, int] = {}
    
    def emit(
        self,
        event_type: AuditEventType,
        tenant_id: str,
        region: str,
        trace_id: str,
        component: str,
        action: str,
        metadata: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        connector_id: Optional[str] = None,
        operation: Optional[str] = None,
        status: str = "success",
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Emit an audit event at a system boundary.
        
        Args:
            event_type: Type of audit event
            tenant_id: Tenant identifier
            region: Region where event occurred
            trace_id: Distributed trace ID
            component: Component emitting the event
            action: Action being performed
            metadata: Additional event metadata (never include secrets)
            user_id: User/identity performing action
            connector_id: Connector identifier (if applicable)
            operation: Operation being performed (if applicable)
            status: Event status (success, failed, denied)
            reason: Reason for failure/denial
        
        Returns:
            The emitted audit event
        """
        event_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        event = {
            "event_id": event_id,
            "event_type": event_type.value,
            "timestamp": timestamp,
            "tenant_id": tenant_id,
            "region": region,
            "trace_id": trace_id,
            "component": component,
            "action": action,
            "status": status,
            "metadata": metadata or {},
        }
        
        # Add optional fields if provided
        if user_id:
            event["user_id"] = user_id
        if connector_id:
            event["connector_id"] = connector_id
        if operation:
            event["operation"] = operation
        if reason:
            event["reason"] = reason
        
        # Store event
        self.events.append(event)
        
        # Track event counts
        key = f"{component}.{event_type.value}"
        self.event_counts[key] = self.event_counts.get(key, 0) + 1
        
        return event
    
    def get_events_by_trace(self, trace_id: str) -> List[Dict[str, Any]]:
        """Get all events for a specific trace ID"""
        return [e for e in self.events if e.get("trace_id") == trace_id]
    
    def get_events_by_type(self, event_type: AuditEventType) -> List[Dict[str, Any]]:
        """Get all events of a specific type"""
        return [e for e in self.events if e.get("event_type") == event_type.value]
    
    def get_events_by_tenant(self, tenant_id: str) -> List[Dict[str, Any]]:
        """Get all events for a specific tenant"""
        return [e for e in self.events if e.get("tenant_id") == tenant_id]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get audit statistics"""
        return {
            "total_events": len(self.events),
            "event_counts": self.event_counts,
            "unique_traces": len(set(e.get("trace_id") for e in self.events)),
            "unique_tenants": len(set(e.get("tenant_id") for e in self.events)),
        }
    
    def print_audit_trail(self, trace_id: str):
        """Print formatted audit trail for a trace"""
        events = self.get_events_by_trace(trace_id)
        
        print(f"\n{'='*80}")
        print(f"AUDIT TRAIL - Trace ID: {trace_id}")
        print(f"{'='*80}")
        
        for i, event in enumerate(events, 1):
            print(f"\n[{i}] {event['timestamp']}")
            print(f"    Component: {event['component']}")
            print(f"    Event Type: {event['event_type']}")
            print(f"    Action: {event['action']}")
            print(f"    Status: {event['status']}")
            
            if event.get('connector_id'):
                print(f"    Connector: {event['connector_id']}")
            if event.get('operation'):
                print(f"    Operation: {event['operation']}")
            if event.get('reason'):
                print(f"    Reason: {event['reason']}")
            
            # Print sanitized metadata
            if event.get('metadata'):
                print(f"    Metadata:")
                for key, value in event['metadata'].items():
                    # Never print secrets
                    if 'secret' in key.lower() or 'token' in key.lower() or 'password' in key.lower():
                        print(f"      {key}: [REDACTED]")
                    else:
                        print(f"      {key}: {value}")
        
        print(f"\n{'='*80}\n")
    
    def verify_audit_completeness(self, trace_id: str) -> Dict[str, Any]:
        """
        Verify audit trail completeness for regulatory compliance.
        Ensures all required boundary events are present.
        """
        events = self.get_events_by_trace(trace_id)
        event_types = {e['event_type'] for e in events}
        
        required_events = {
            AuditEventType.HUB_REQUEST.value,
            AuditEventType.GATEWAY_REQUEST.value,
            AuditEventType.POLICY_CHECK.value,
            AuditEventType.SHIM_REQUEST.value,
            AuditEventType.CONNECTOR_REQUEST.value,
        }
        
        missing_events = required_events - event_types
        
        return {
            "complete": len(missing_events) == 0,
            "total_events": len(events),
            "required_events_present": len(required_events & event_types),
            "missing_events": list(missing_events),
            "has_policy_check": AuditEventType.POLICY_CHECK.value in event_types,
            "has_token_exchange": AuditEventType.SHIM_TOKEN_EXCHANGE.value in event_types,
            "has_filtering": AuditEventType.SHIM_FILTER_APPLIED.value in event_types,
        }
    
    def generate_evidence_report(self, tenant_id: str) -> Dict[str, Any]:
        """
        Generate evidence report for regulatory compliance.
        Shows proof of controls: policy checks, token mediation, filtering, residency.
        """
        tenant_events = self.get_events_by_tenant(tenant_id)
        
        policy_checks = [e for e in tenant_events if e['event_type'] == AuditEventType.POLICY_CHECK.value]
        policy_denials = [e for e in tenant_events if e['event_type'] == AuditEventType.POLICY_DENIED.value]
        token_exchanges = [e for e in tenant_events if e['event_type'] == AuditEventType.SHIM_TOKEN_EXCHANGE.value]
        filtering_events = [e for e in tenant_events if e['event_type'] == AuditEventType.SHIM_FILTER_APPLIED.value]
        secret_accesses = [e for e in tenant_events if e['event_type'] == AuditEventType.SECRET_ACCESS.value]
        
        return {
            "tenant_id": tenant_id,
            "report_timestamp": datetime.utcnow().isoformat() + "Z",
            "total_events": len(tenant_events),
            "summary": {
                "policy_checks_performed": len(policy_checks),
                "policy_denials": len(policy_denials),
                "token_exchanges": len(token_exchanges),
                "filtering_applied": len(filtering_events),
                "secret_accesses": len(secret_accesses),
            },
            "evidence": {
                "secrets_never_exposed": all(
                    'token_hash' in e['metadata'] for e in token_exchanges
                ),
                "policy_enforcement_active": len(policy_checks) > 0,
                "response_filtering_active": len(filtering_events) > 0,
            }
        }
    
    def export_to_json(self, output_dir: str = "output"):
        """
        Export audit events to JSON files in output directory.
        Creates organized files by trace_id for easy analysis.
        
        Args:
            output_dir: Directory to write JSON files
        """
        import os
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Export all events
        all_events_file = os.path.join(output_dir, "all_events.json")
        with open(all_events_file, 'w') as f:
            json.dump(self.events, f, indent=2)
        
        # Export by trace_id
        traces = {}
        for event in self.events:
            trace_id = event.get("trace_id")
            if trace_id not in traces:
                traces[trace_id] = []
            traces[trace_id].append(event)
        
        # Write each trace to separate file
        traces_dir = os.path.join(output_dir, "traces")
        os.makedirs(traces_dir, exist_ok=True)
        
        for trace_id, events in traces.items():
            trace_file = os.path.join(traces_dir, f"{trace_id}.json")
            with open(trace_file, 'w') as f:
                json.dump({
                    "trace_id": trace_id,
                    "event_count": len(events),
                    "events": events
                }, f, indent=2)
        
        # Export summary statistics
        stats_file = os.path.join(output_dir, "statistics.json")
        stats = self.get_statistics()
        stats["export_timestamp"] = datetime.utcnow().isoformat() + "Z"
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        # Export by event type
        by_type_dir = os.path.join(output_dir, "by_event_type")
        os.makedirs(by_type_dir, exist_ok=True)
        
        event_types = {}
        for event in self.events:
            event_type = event.get("event_type")
            if event_type not in event_types:
                event_types[event_type] = []
            event_types[event_type].append(event)
        
        for event_type, events in event_types.items():
            type_file = os.path.join(by_type_dir, f"{event_type.replace('.', '_')}.json")
            with open(type_file, 'w') as f:
                json.dump({
                    "event_type": event_type,
                    "event_count": len(events),
                    "events": events
                }, f, indent=2)
        
        # Export threat validation events separately
        threat_events = [e for e in self.events if e.get("event_type") == "policy.evaluation"]
        if threat_events:
            threat_file = os.path.join(output_dir, "threat_validation.json")
            with open(threat_file, 'w') as f:
                json.dump({
                    "description": "Threat Model Validation Events",
                    "event_count": len(threat_events),
                    "events": threat_events
                }, f, indent=2)
        
        return {
            "output_dir": output_dir,
            "files_created": {
                "all_events": all_events_file,
                "statistics": stats_file,
                "trace_count": len(traces),
                "event_type_count": len(event_types),
                "threat_events": len(threat_events)
            }
        }


# Global audit service instance
audit_service = AuditService()
