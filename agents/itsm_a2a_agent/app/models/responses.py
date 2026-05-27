"""A2A protocol response models using SDK."""

from typing import Any, Dict, List, Optional, ClassVar
from pydantic import BaseModel

# Import A2A SDK models for creating responses, not as Pydantic field types
from a2a.types import (
    TaskStatus,
    SendMessageResponse,
    Artifact,
)


class A2AResponse(BaseModel):
    """A2A protocol response wrapper."""
    
    state: str
    artifacts: List[Dict[str, Any]] = []
    task_id: Optional[str] = None
    
    def to_sdk_response(self) -> SendMessageResponse:
        """Convert to SDK response."""
        return SendMessageResponse(
            status=TaskStatus(state=self.state),
            artifacts=[Artifact(**artifact) if isinstance(artifact, dict) else artifact for artifact in self.artifacts],
        )


class A2AError(BaseModel):
    """A2A protocol error response (JSON-RPC 2.0 compatible)."""
    
    code: int
    message: str
    data: Optional[Dict[str, Any]] = None
    
    # Standard JSON-RPC 2.0 error codes (class constants)
    PARSE_ERROR: ClassVar[int] = -32700
    INVALID_REQUEST: ClassVar[int] = -32600
    METHOD_NOT_FOUND: ClassVar[int] = -32601
    INVALID_PARAMS: ClassVar[int] = -32602
    INTERNAL_ERROR: ClassVar[int] = -32603
    APPLICATION_ERROR: ClassVar[int] = -32000
