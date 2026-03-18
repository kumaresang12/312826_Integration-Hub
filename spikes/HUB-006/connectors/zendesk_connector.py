"""
Mock Zendesk Connector
Simulates Zendesk Support with OAuth 2.0 JWT Bearer authentication.
"""
from typing import Dict, Any, Optional
from datetime import datetime

from audit import audit_service, AuditEventType


class ZendeskConnector:
    """
    Mock Zendesk connector with OAuth JWT authentication.
    
    In production, this would make real API calls to Zendesk.
    For the POC, it simulates support ticket responses with sensitive data.
    """
    
    def __init__(self):
        # Mock ticket store
        self.tickets = {
            "1001": {
                "id": 1001,
                "subject": "Cannot access account",
                "description": "Customer locked out. Email: customer@example.com, Phone: 555-111-2222. Credit card ending in 4567 on file.",
                "status": "open",
                "priority": "high",
                "requester": {
                    "id": 5001,
                    "name": "Sarah Miller",
                    "email": "sarah.miller@example.com",
                    "phone": "555-111-2222",
                    "user_fields": {
                        "customer_id": "CUST-98765",
                        "account_number": "ACC-123456789",
                        "ssn_last_four": "6789"
                    }
                },
                "assignee": {
                    "id": 6001,
                    "name": "Support Agent",
                    "email": "agent1@support.zendesk.com"
                },
                "comments": [
                    {
                        "id": 10001,
                        "type": "Comment",
                        "body": "We've verified your identity using SSN ending in 6789. Resetting password now.",
                        "author_id": 6001,
                        "public": False,  # Private comment
                        "created_at": "2026-01-10T14:30:00Z"
                    },
                    {
                        "id": 10002,
                        "type": "Comment",
                        "body": "Your account has been unlocked. Please check your email.",
                        "author_id": 6001,
                        "public": True,
                        "created_at": "2026-01-10T14:35:00Z"
                    }
                ],
                "tags": ["account_access", "locked", "urgent"],
                "created_at": "2026-01-10T14:00:00Z",
                "updated_at": "2026-01-10T14:35:00Z"
            },
            "1002": {
                "id": 1002,
                "subject": "Billing inquiry - duplicate charge",
                "description": "Charged twice for subscription. Card number: 5555-4444-3333-2222. Please refund.",
                "status": "pending",
                "priority": "normal",
                "requester": {
                    "id": 5002,
                    "name": "Michael Chen",
                    "email": "m.chen@business.com",
                    "phone": "555-333-4444",
                    "user_fields": {
                        "customer_id": "CUST-54321",
                        "billing_account": "BILL-987654"
                    }
                },
                "assignee": {
                    "id": 6002,
                    "name": "Billing Specialist",
                    "email": "billing@support.zendesk.com"
                },
                "comments": [
                    {
                        "id": 10003,
                        "type": "Comment",
                        "body": "Investigating the duplicate charge. Bank ref: REF-789456123",
                        "author_id": 6002,
                        "public": False,
                        "created_at": "2026-01-12T10:15:00Z"
                    }
                ],
                "tags": ["billing", "refund", "duplicate_charge"],
                "created_at": "2026-01-12T09:30:00Z",
                "updated_at": "2026-01-12T10:15:00Z"
            }
        }
        
        self.users = {
            "5001": {
                "id": 5001,
                "name": "Sarah Miller",
                "email": "sarah.miller@example.com",
                "phone": "555-111-2222",
                "role": "end-user",
                "user_fields": {
                    "customer_id": "CUST-98765",
                    "account_number": "ACC-123456789",
                    "ssn_last_four": "6789",
                    "date_of_birth": "1985-06-15"
                },
                "created_at": "2025-03-10T12:00:00Z"
            },
            "5002": {
                "id": 5002,
                "name": "Michael Chen",
                "email": "m.chen@business.com",
                "phone": "555-333-4444",
                "role": "end-user",
                "user_fields": {
                    "customer_id": "CUST-54321",
                    "billing_account": "BILL-987654",
                    "tax_id": "98-7654321"
                },
                "created_at": "2025-08-22T15:30:00Z"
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
        
        CRITICAL: This method receives a JWT ACCESS TOKEN, not raw JWT or private key.
        
        Args:
            operation: Operation to perform
            payload: Operation-specific payload
            auth: Authentication (access token only, NOT JWT or private key)
            metadata: Request metadata (trace_id, etc.)
        
        Returns:
            Operation response
        """
        tenant_id = metadata.get("tenant_id", "unknown")
        region = metadata.get("region", "unknown")
        trace_id = metadata.get("trace_id", "unknown")
        
        # Verify we received an access token, NOT raw JWT or private key
        if "token" not in auth:
            raise Exception("No token provided to connector")
        
        if "jwt" in auth or "private_key" in auth or "client_secret" in auth:
            raise Exception("SECURITY VIOLATION: Raw JWT/keys should NEVER reach connector")
        
        # Audit connector request
        audit_service.emit(
            event_type=AuditEventType.CONNECTOR_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="connector",
            action=f"zendesk.{operation}",
            metadata={
                "operation": operation,
                "has_token": True,
                "has_raw_jwt": False,  # CRITICAL: always False
                "subdomain": auth.get("subdomain", ""),
            },
            connector_id="zendesk",
            operation=operation
        )
        
        # Route to operation handler
        try:
            if operation == "get_ticket":
                result = self._get_ticket(payload)
            elif operation == "list_tickets":
                result = self._list_tickets(payload)
            elif operation == "create_ticket":
                result = self._create_ticket(payload)
            elif operation == "update_ticket":
                result = self._update_ticket(payload)
            elif operation == "add_comment":
                result = self._add_comment(payload)
            elif operation == "get_user":
                result = self._get_user(payload)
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
            action=f"zendesk.{operation}.response",
            metadata={
                "operation": operation,
                "success": result.get("success", False),
                "record_count": result.get("record_count", 0) if isinstance(result, dict) else 0,
            },
            connector_id="zendesk",
            operation=operation,
            status=status
        )
        
        return result
    
    def _get_ticket(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Get ticket by ID"""
        ticket_id = str(payload.get("ticket_id", ""))
        
        if not ticket_id:
            return {
                "success": False,
                "error": "ticket_id required"
            }
        
        ticket = self.tickets.get(ticket_id)
        
        if not ticket:
            return {
                "success": False,
                "error": f"Ticket {ticket_id} not found"
            }
        
        return {
            "success": True,
            "data": {
                "ticket": ticket
            },
            "record_count": 1
        }
    
    def _list_tickets(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """List tickets with optional filters"""
        status = payload.get("status")
        priority = payload.get("priority")
        
        filtered = list(self.tickets.values())
        
        if status:
            filtered = [t for t in filtered if t["status"] == status]
        
        if priority:
            filtered = [t for t in filtered if t["priority"] == priority]
        
        return {
            "success": True,
            "data": {
                "tickets": filtered,
                "count": len(filtered)
            },
            "record_count": len(filtered)
        }
    
    def _create_ticket(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new ticket"""
        # Support both nested {"ticket": {...}} and flat payload formats
        ticket_data = payload.get("ticket", payload)
        
        if not ticket_data.get("subject"):
            return {
                "success": False,
                "error": "subject required"
            }
        
        ticket_id = str(max([int(k) for k in self.tickets.keys()]) + 1)
        
        new_ticket = {
            "id": int(ticket_id),
            "subject": ticket_data.get("subject"),
            "description": ticket_data.get("description", ""),
            "status": "new",
            "priority": ticket_data.get("priority", "normal"),
            "requester": ticket_data.get("requester"),
            "created_at": datetime.now().isoformat() + "Z",
            "updated_at": datetime.now().isoformat() + "Z"
        }
        
        self.tickets[ticket_id] = new_ticket
        
        return {
            "success": True,
            "data": new_ticket,
            "record_count": 1
        }
    
    def _update_ticket(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing ticket"""
        ticket_id = str(payload.get("ticket_id", ""))
        updates = payload.get("updates", {})
        
        if not ticket_id:
            return {
                "success": False,
                "error": "ticket_id required"
            }
        
        ticket = self.tickets.get(ticket_id)
        
        if not ticket:
            return {
                "success": False,
                "error": f"Ticket {ticket_id} not found"
            }
        
        # Apply updates
        ticket.update(updates)
        ticket["updated_at"] = datetime.now().isoformat() + "Z"
        
        return {
            "success": True,
            "data": {
                "ticket": ticket
            },
            "record_count": 1
        }
    
    def _add_comment(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Add a comment to a ticket"""
        ticket_id = str(payload.get("ticket_id", ""))
        comment_body = payload.get("body", "")
        public = payload.get("public", True)
        
        if not ticket_id or not comment_body:
            return {
                "success": False,
                "error": "ticket_id and body required"
            }
        
        ticket = self.tickets.get(ticket_id)
        
        if not ticket:
            return {
                "success": False,
                "error": f"Ticket {ticket_id} not found"
            }
        
        comment_id = max([c["id"] for c in ticket.get("comments", [])], default=10000) + 1
        
        new_comment = {
            "id": comment_id,
            "type": "Comment",
            "body": comment_body,
            "author_id": 6001,  # Mock agent
            "public": public,
            "created_at": datetime.now().isoformat() + "Z"
        }
        
        if "comments" not in ticket:
            ticket["comments"] = []
        
        ticket["comments"].append(new_comment)
        ticket["updated_at"] = datetime.now().isoformat() + "Z"
        
        return {
            "success": True,
            "data": {
                "comment": new_comment
            },
            "record_count": 1
        }
    
    def _get_user(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Get user by ID"""
        user_id = str(payload.get("user_id", ""))
        
        if not user_id:
            return {
                "success": False,
                "error": "user_id required"
            }
        
        user = self.users.get(user_id)
        
        if not user:
            return {
                "success": False,
                "error": f"User {user_id} not found"
            }
        
        return {
            "success": True,
            "data": {
                "user": user
            },
            "record_count": 1
        }


# Global connector instance
zendesk_connector = ZendeskConnector()
