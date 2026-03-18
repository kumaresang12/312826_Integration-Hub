"""
Metadata Builder - Centralized metadata management for SSE events
Provides consistent metadata structure across all services with easy extensibility
"""

import time
import uuid
from typing import Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class MetadataContext:
    """
    Core context for metadata generation
    Holds base fields that are commonly used across all services
    """
    tenant_id: str
    transaction_id: Optional[str] = None
    product_caller: Optional[str] = None
    model: Optional[str] = None
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Additional custom fields
    custom_fields: Dict[str, Any] = field(default_factory=dict)


class MetadataBuilder:
    """
    Builder class for creating consistent metadata across the project
    
    Features:
    - Consistent base structure
    - Easy field addition/removal
    - Context-specific extensions (streaming, execution, agentic)
    - Fluent API for easy usage
    
    Usage:
        # Basic usage
        builder = MetadataBuilder(tenant_id="tenant1", transaction_id="txn-123")
        metadata = builder.build()
        
        # With custom fields
        metadata = builder.with_field("custom_key", "value").build()
        
        # For streaming context
        metadata = builder.for_streaming(chunk_index=0, elapsed_ms=100).build()
        
        # For execution context
        metadata = builder.for_execution(execution_id="exec-123", step_count=5).build()
    """
    
    def __init__(
        self,
        tenant_id: str,
        transaction_id: Optional[str] = None,
        product_caller: Optional[str] = None,
        model: Optional[str] = None,
        session_id: Optional[str] = None,
        **custom_fields
    ):
        """
        Initialize metadata builder with core context
        
        Args:
            tenant_id: Tenant identifier (required)
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier
            model: Model name being used
            session_id: Session ID (auto-generated if not provided)
            **custom_fields: Any additional custom fields
        """
        self.context = MetadataContext(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=model,
            session_id=session_id or str(uuid.uuid4()),
            custom_fields=custom_fields
        )
        self._extra_fields: Dict[str, Any] = {}
    
    def with_field(self, key: str, value: Any) -> "MetadataBuilder":
        """
        Add a custom field to metadata (fluent API)
        
        Args:
            key: Field name
            value: Field value
            
        Returns:
            Self for chaining
        """
        self._extra_fields[key] = value
        return self
    
    def with_fields(self, fields: Dict[str, Any]) -> "MetadataBuilder":
        """
        Add multiple custom fields at once
        
        Args:
            fields: Dictionary of fields to add
            
        Returns:
            Self for chaining
        """
        self._extra_fields.update(fields)
        return self
    
    def for_streaming(
        self,
        chunk_index: Optional[int] = None,
        elapsed_ms: Optional[int] = None,
        timestamp: Optional[float] = None,
        include_timestamp: bool = True
    ) -> "MetadataBuilder":
        """
        Add streaming-specific fields
        
        Args:
            chunk_index: Current chunk index
            elapsed_ms: Elapsed time in milliseconds
            timestamp: Current timestamp (auto-generated if include_timestamp=True and not provided)
            include_timestamp: Whether to include timestamp (default: True)
            
        Returns:
            Self for chaining
        """
        if chunk_index is not None:
            self._extra_fields["chunk_index"] = chunk_index
        if elapsed_ms is not None:
            self._extra_fields["elapsed_ms"] = elapsed_ms
        if timestamp is not None:
            self._extra_fields["timestamp"] = timestamp
        elif include_timestamp:
            self._extra_fields["timestamp"] = time.time()
        return self
    
    def for_execution(
        self,
        execution_id: Optional[str] = None,
        step_count: Optional[int] = None,
        step_id: Optional[str] = None,
        agent_used: Optional[str] = None
    ) -> "MetadataBuilder":
        """
        Add execution-specific fields
        
        Args:
            execution_id: Execution identifier
            step_count: Total number of steps
            step_id: Current step identifier
            agent_used: Agent that executed the step
            
        Returns:
            Self for chaining
        """
        if execution_id is not None:
            self._extra_fields["execution_id"] = execution_id
        if step_count is not None:
            self._extra_fields["step_count"] = step_count
        if step_id is not None:
            self._extra_fields["step_id"] = step_id
        if agent_used is not None:
            self._extra_fields["agent_used"] = agent_used
        return self
    
    def for_agentic(
        self,
        agentic_mode: bool = True,
        agentic_state: Optional[str] = None,
        turn_count: Optional[int] = None,
        conversation_id: Optional[str] = None
    ) -> "MetadataBuilder":
        """
        Add agentic-mode specific fields
        
        Args:
            agentic_mode: Whether agentic mode is enabled
            agentic_state: Current agentic state
            turn_count: Number of turns in the conversation
            conversation_id: Conversation identifier
            
        Returns:
            Self for chaining
        """
        if agentic_mode is not None:
            self._extra_fields["agentic_mode"] = agentic_mode
        if agentic_state is not None:
            self._extra_fields["agentic_state"] = agentic_state
        if turn_count is not None:
            self._extra_fields["turn_count"] = turn_count
        if conversation_id is not None:
            self._extra_fields["conversation_id"] = conversation_id
        return self
    
    def build(self) -> Dict[str, Any]:
        """
        Build the final metadata dictionary
        
        Returns:
            Complete metadata dictionary with all fields
        """
        metadata = {
            "tenant_id": self.context.tenant_id,
            "transaction_id": self.context.transaction_id,
            "product_caller": self.context.product_caller,
            "model": self.context.model,
            "session_id": self.context.session_id,
        }
        
        # Add custom fields from context
        metadata.update(self.context.custom_fields)
        
        # Add extra fields from builder methods
        metadata.update(self._extra_fields)
        
        # Remove None values to keep metadata clean
        return {k: v for k, v in metadata.items() if v is not None}
    
    @staticmethod
    def create_base_metadata(
        tenant_id: str,
        transaction_id: Optional[str] = None,
        product_caller: Optional[str] = None,
        model: Optional[str] = None,
        session_id: Optional[str] = None,
        **custom_fields
    ) -> Dict[str, Any]:
        """
        Quick helper to create base metadata without builder pattern
        
        Args:
            tenant_id: Tenant identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            model: Model name
            session_id: Session ID
            **custom_fields: Additional custom fields
            
        Returns:
            Base metadata dictionary
        """
        builder = MetadataBuilder(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=model,
            session_id=session_id,
            **custom_fields
        )
        return builder.build()
    
    @staticmethod
    def create_streaming_metadata(
        tenant_id: str,
        transaction_id: Optional[str] = None,
        product_caller: Optional[str] = None,
        model: Optional[str] = None,
        session_id: Optional[str] = None,
        chunk_index: int = 0,
        start_time: Optional[float] = None,
        **custom_fields
    ) -> Dict[str, Any]:
        """
        Quick helper to create streaming metadata
        
        Args:
            tenant_id: Tenant identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            model: Model name
            session_id: Session ID
            chunk_index: Current chunk index
            start_time: Stream start time (for elapsed calculation)
            **custom_fields: Additional custom fields
            
        Returns:
            Streaming metadata dictionary
        """
        elapsed_ms = int((time.time() - start_time) * 1000) if start_time else None
        
        builder = MetadataBuilder(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=model,
            session_id=session_id,
            **custom_fields
        )
        
        return builder.for_streaming(
            chunk_index=chunk_index,
            elapsed_ms=elapsed_ms,
            timestamp=time.time()
        ).build()
    
    @staticmethod
    def create_execution_metadata(
        tenant_id: str,
        execution_id: str,
        transaction_id: Optional[str] = None,
        product_caller: Optional[str] = None,
        step_id: Optional[str] = None,
        agent_used: Optional[str] = None,
        **custom_fields
    ) -> Dict[str, Any]:
        """
        Quick helper to create execution metadata
        
        Args:
            tenant_id: Tenant identifier
            execution_id: Execution identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            step_id: Current step identifier
            agent_used: Agent that executed
            **custom_fields: Additional custom fields
            
        Returns:
            Execution metadata dictionary
        """
        builder = MetadataBuilder(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            **custom_fields
        )
        
        return builder.for_execution(
            execution_id=execution_id,
            step_id=step_id,
            agent_used=agent_used
        ).build()


# Convenience function for backward compatibility
def build_metadata(
    tenant_id: str,
    transaction_id: Optional[str] = None,
    product_caller: Optional[str] = None,
    model: Optional[str] = None,
    session_id: Optional[str] = None,
    **custom_fields
) -> Dict[str, Any]:
    """
    Convenience function to build base metadata
    Backward compatible with existing code
    """
    return MetadataBuilder.create_base_metadata(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        product_caller=product_caller,
        model=model,
        session_id=session_id,
        **custom_fields
    )
