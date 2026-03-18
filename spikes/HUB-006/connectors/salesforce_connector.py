"""
Mock Salesforce Connector
Simulates a Salesforce connector that receives requests from the Auth Shim.

CRITICAL: This connector NEVER sees raw credentials, only tokens.
"""
from typing import Dict, Any, Optional
from datetime import datetime

from audit import audit_service, AuditEventType


class SalesforceConnector:
    """
    Mock Salesforce connector.
    
    In production, this would make real API calls to Salesforce.
    For the POC, it simulates responses with sensitive data.
    """
    
    def __init__(self):
        # Mock data store
        self.accounts = {
            "001": {
                "Id": "001",
                "Name": "Acme Corporation",
                "Phone": "555-123-4567",
                "Email": "contact@acme.com",
                "AnnualRevenue": 5000000,
                "BillingStreet": "123 Main St",
                "BillingCity": "San Francisco",
                "BillingState": "CA",
                "BillingPostalCode": "94105",
                "Owner": {
                    "Name": "John Doe",
                    "Email": "john.doe@salesforce.com",
                    "Phone": "555-987-6543"
                }
            },
            "002": {
                "Id": "002",
                "Name": "TechStart Inc",
                "Phone": "555-222-3333",
                "Email": "info@techstart.com",
                "AnnualRevenue": 1200000,
                "BillingStreet": "456 Tech Ave",
                "BillingCity": "Austin",
                "BillingState": "TX",
                "BillingPostalCode": "78701",
                "Owner": {
                    "Name": "Jane Smith",
                    "Email": "jane.smith@salesforce.com",
                    "Phone": "555-444-5555"
                }
            }
        }
        
        self.contacts = [
            {
                "Id": "003",
                "FirstName": "Alice",
                "LastName": "Johnson",
                "Email": "alice.johnson@acme.com",
                "Phone": "555-111-2222",
                "Title": "VP of Sales",
                "AccountId": "001",
                "SSN": "123-45-6789",  # Sensitive PII that should be filtered
            },
            {
                "Id": "004",
                "FirstName": "Bob",
                "LastName": "Williams",
                "Email": "bob.williams@techstart.com",
                "Phone": "555-333-4444",
                "Title": "CTO",
                "AccountId": "002",
                "SSN": "987-65-4321",  # Sensitive PII that should be filtered
            }
        ]
    
    def invoke(
        self,
        operation: str,
        payload: Dict[str, Any],
        auth: Dict[str, str],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Invoke connector operation.
        
        CRITICAL: This method receives a TOKEN, not raw credentials.
        
        Args:
            operation: Operation to perform
            payload: Operation-specific payload
            auth: Authentication (token only, NOT credentials)
            metadata: Request metadata (trace_id, etc.)
        
        Returns:
            Operation response
        """
        tenant_id = metadata.get("tenant_id", "unknown")
        region = metadata.get("region", "unknown")
        trace_id = metadata.get("trace_id", "unknown")
        
        # Verify we received a token, NOT credentials
        if "token" not in auth:
            raise Exception("No token provided to connector")
        
        if "client_secret" in auth or "password" in auth:
            raise Exception("SECURITY VIOLATION: Raw credentials should NEVER reach connector")
        
        # Audit connector request
        audit_service.emit(
            event_type=AuditEventType.CONNECTOR_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="connector",
            action=f"salesforce.{operation}",
            metadata={
                "operation": operation,
                "has_token": True,
                "has_credentials": False,  # CRITICAL: always False
                "instance_url": auth.get("instance_url", ""),
            },
            connector_id="salesforce",
            operation=operation
        )
        
        # Route to operation handler
        try:
            if operation == "get_account":
                result = self._get_account(payload)
            elif operation == "query":
                result = self._query(payload)
            elif operation == "list_contacts":
                result = self._list_contacts(payload)
            elif operation == "create_lead":
                result = self._create_lead(payload)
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
            action=f"salesforce.{operation}.response",
            metadata={
                "operation": operation,
                "success": result.get("success", False),
                "record_count": result.get("record_count", 0) if isinstance(result, dict) else 0,
            },
            connector_id="salesforce",
            operation=operation,
            status=status
        )
        
        return result
    
    def _get_account(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Get account by ID"""
        account_id = payload.get("account_id")
        
        if not account_id:
            return {
                "success": False,
                "error": "account_id required"
            }
        
        account = self.accounts.get(account_id)
        
        if not account:
            return {
                "success": False,
                "error": f"Account {account_id} not found"
            }
        
        return {
            "success": True,
            "data": account,
            "record_count": 1
        }
    
    def _query(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute SOQL query"""
        query = payload.get("query", "")
        
        # Simple mock query parsing
        if "Account" in query:
            return {
                "success": True,
                "data": {
                    "records": list(self.accounts.values()),
                    "totalSize": len(self.accounts)
                },
                "record_count": len(self.accounts)
            }
        elif "Contact" in query:
            return {
                "success": True,
                "data": {
                    "records": self.contacts,
                    "totalSize": len(self.contacts)
                },
                "record_count": len(self.contacts)
            }
        else:
            return {
                "success": True,
                "data": {
                    "records": [],
                    "totalSize": 0
                },
                "record_count": 0
            }
    
    def _list_contacts(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """List contacts"""
        account_id = payload.get("account_id")
        
        if account_id:
            filtered = [c for c in self.contacts if c["AccountId"] == account_id]
            return {
                "success": True,
                "data": filtered,
                "record_count": len(filtered)
            }
        
        return {
            "success": True,
            "data": self.contacts,
            "record_count": len(self.contacts)
        }
    
    def _create_lead(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create a lead"""
        lead_data = payload.get("lead", {})
        
        if not lead_data.get("LastName"):
            return {
                "success": False,
                "error": "LastName required"
            }
        
        lead_id = f"00Q{len(self.contacts) + 1:05d}"
        
        return {
            "success": True,
            "data": {
                "id": lead_id,
                "created": True,
                **lead_data
            },
            "record_count": 1
        }


# Global connector instance
salesforce_connector = SalesforceConnector()
