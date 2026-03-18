"""
Mock ServiceNow Connector
Simulates ServiceNow ITSM with API Key authentication.
"""
from typing import Dict, Any, Optional
from datetime import datetime

from audit import audit_service, AuditEventType


class ServiceNowConnector:
    """
    Mock ServiceNow connector with API Key authentication.
    
    In production, this would make real API calls to ServiceNow.
    For the POC, it simulates ITSM responses with sensitive data.
    """
    
    def __init__(self):
        # Mock incident store
        self.incidents = {
            "INC0010001": {
                "number": "INC0010001",
                "short_description": "Laptop not connecting to VPN",
                "description": "User reports unable to connect. Contact: john.doe@acme.com, Phone: 555-123-4567",
                "priority": "3 - Moderate",
                "state": "In Progress",
                "caller_id": {
                    "name": "John Doe",
                    "email": "john.doe@acme.com",
                    "phone": "555-123-4567",
                    "employee_number": "EMP-12345",
                    "ssn": "123-45-6789"  # Sensitive PII
                },
                "assigned_to": {
                    "name": "Jane Smith",
                    "email": "jane.smith@it.acme.com"
                },
                "work_notes": "Checked VPN logs. User IP: 192.168.1.100. Credentials verified.",
                "comments": "Please reset password. Temp password: TempPass123!",
                "sys_created_on": "2026-01-10 14:30:00",
                "sys_updated_on": "2026-01-12 09:15:00"
            },
            "INC0010002": {
                "number": "INC0010002",
                "short_description": "Payment processing error",
                "description": "Customer payment failed. Card: 4532-1234-5678-9010, Amount: $1,250.00",
                "priority": "2 - High",
                "state": "New",
                "caller_id": {
                    "name": "Alice Johnson",
                    "email": "alice.j@company.com",
                    "phone": "555-987-6543",
                    "employee_number": "EMP-67890",
                    "personal_id": "987654321"
                },
                "assigned_to": None,
                "work_notes": "Internal note: Customer bank account ending in 4567",
                "comments": "",
                "sys_created_on": "2026-01-13 16:45:00",
                "sys_updated_on": "2026-01-13 16:45:00"
            }
        }
        
        self.change_requests = {
            "CHG0030001": {
                "number": "CHG0030001",
                "short_description": "Database upgrade to v12.5",
                "description": "Upgrade production database. Admin creds in secure vault.",
                "priority": "2 - High",
                "state": "Scheduled",
                "risk": "Medium",
                "implementation_plan": "1. Backup DB\n2. Stop services\n3. Run upgrade scripts",
                "rollback_plan": "Restore from backup if issues occur",
                "requested_by": {
                    "name": "Bob Williams",
                    "email": "bob.w@acme.com"
                }
            }
        }
    
    def invoke(
        self,
        operation: str,
        payload: Dict[str, Any],
        auth: Dict[str, str],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Invoke connector operation.
        
        CRITICAL: This method receives an API KEY token, not raw credentials.
        
        Args:
            operation: Operation to perform
            payload: Operation-specific payload
            auth: Authentication (API key token only, NOT raw key)
            metadata: Request metadata (trace_id, etc.)
        
        Returns:
            Operation response
        """
        tenant_id = metadata.get("tenant_id", "unknown")
        region = metadata.get("region", "unknown")
        trace_id = metadata.get("trace_id", "unknown")
        
        # Verify we received a token, NOT raw API key
        if "token" not in auth:
            raise Exception("No token provided to connector")
        
        if "api_key" in auth or "raw_key" in auth:
            raise Exception("SECURITY VIOLATION: Raw API key should NEVER reach connector")
        
        # Audit connector request
        audit_service.emit(
            event_type=AuditEventType.CONNECTOR_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="connector",
            action=f"servicenow.{operation}",
            metadata={
                "operation": operation,
                "has_token": True,
                "has_raw_key": False,  # CRITICAL: always False
                "instance_url": auth.get("instance_url", ""),
            },
            connector_id="servicenow",
            operation=operation
        )
        
        # Route to operation handler
        try:
            if operation == "get_incident":
                result = self._get_incident(payload)
            elif operation == "list_incidents" or operation == "query_incidents":
                result = self._list_incidents(payload)
            elif operation == "create_incident":
                result = self._create_incident(payload)
            elif operation == "update_incident":
                result = self._update_incident(payload)
            elif operation == "get_change_request":
                result = self._get_change_request(payload)
            elif operation == "create_change_request":
                result = self._create_change_request(payload)
            else:
                result = {
                    "success": False,
                    "error": f"Unknown operation: {operation}"
                }
            
            status = "success" if result.get("success", True) else "failed"
        except Exception as e:
            result = {
                "success": False,
                "error": str(e)
            }
            status = "failed"
        
        # Audit connector response
        audit_service.emit(
            event_type=AuditEventType.CONNECTOR_RESPONSE,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="connector",
            action=f"servicenow.{operation}.response",
            metadata={
                "operation": operation,
                "success": result.get("success", False),
                "record_count": result.get("record_count", 0) if isinstance(result, dict) else 0,
            },
            connector_id="servicenow",
            operation=operation,
            status=status
        )
        
        return result
    
    def _get_incident(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Get incident by number"""
        incident_number = payload.get("incident_number")
        
        if not incident_number:
            return {
                "success": False,
                "error": "incident_number required"
            }
        
        incident = self.incidents.get(incident_number)
        
        if not incident:
            return {
                "success": False,
                "error": f"Incident {incident_number} not found"
            }
        
        return {
            "success": True,
            "data": incident,
            "record_count": 1
        }
    
    def _list_incidents(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """List incidents with optional filters"""
        state = payload.get("state")
        priority = payload.get("priority")
        
        filtered = list(self.incidents.values())
        
        if state:
            filtered = [inc for inc in filtered if inc["state"] == state]
        
        if priority:
            filtered = [inc for inc in filtered if inc["priority"] == priority]
        
        return {
            "success": True,
            "data": {
                "result": filtered,
                "total": len(filtered)
            },
            "record_count": len(filtered)
        }
    
    def _create_incident(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new incident"""
        # Support both nested {"incident": {...}} and flat payload formats
        incident_data = payload.get("incident", payload)
        
        if not incident_data.get("short_description"):
            return {
                "success": False,
                "error": "short_description required"
            }
        
        incident_number = f"INC{len(self.incidents) + 10001:07d}"
        sys_id = f"sys_{incident_number.lower()}"
        
        new_incident = {
            "sys_id": sys_id,
            "number": incident_number,
            "short_description": incident_data.get("short_description"),
            "description": incident_data.get("description", ""),
            "priority": incident_data.get("priority", "4 - Low"),
            "urgency": incident_data.get("urgency", "3"),
            "impact": incident_data.get("impact", "3"),
            "state": "New",
            "caller_id": incident_data.get("caller_id"),
            "sys_created_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.incidents[incident_number] = new_incident
        
        return {
            "success": True,
            "data": new_incident,
            "record_count": 1
        }
    
    def _update_incident(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing incident"""
        incident_number = payload.get("incident_number")
        updates = payload.get("updates", {})
        
        if not incident_number:
            return {
                "success": False,
                "error": "incident_number required"
            }
        
        incident = self.incidents.get(incident_number)
        
        if not incident:
            return {
                "success": False,
                "error": f"Incident {incident_number} not found"
            }
        
        # Apply updates
        incident.update(updates)
        incident["sys_updated_on"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        return {
            "success": True,
            "data": {
                "result": incident
            },
            "record_count": 1
        }
    
    def _get_change_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Get change request by number"""
        change_number = payload.get("change_number")
        
        if not change_number:
            return {
                "success": False,
                "error": "change_number required"
            }
        
        change = self.change_requests.get(change_number)
        
        if not change:
            return {
                "success": False,
                "error": f"Change request {change_number} not found"
            }
        
        return {
            "success": True,
            "data": change,
            "record_count": 1
        }
    
    def _create_change_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new change request"""
        change_data = payload.get("change_request", {})
        
        if not change_data.get("short_description"):
            return {
                "success": False,
                "error": "short_description required"
            }
        
        change_number = f"CHG{len(self.change_requests) + 30001:07d}"
        
        new_change = {
            "number": change_number,
            "short_description": change_data.get("short_description"),
            "description": change_data.get("description", ""),
            "priority": change_data.get("priority", "3 - Moderate"),
            "state": "New",
            "risk": change_data.get("risk", "Low"),
            "requested_by": change_data.get("requested_by")
        }
        
        self.change_requests[change_number] = new_change
        
        return {
            "success": True,
            "data": {
                "result": new_change
            },
            "record_count": 1
        }


# Global connector instance
servicenow_connector = ServiceNowConnector()
