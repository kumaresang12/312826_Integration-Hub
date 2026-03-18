"""
Plan schema definition - Kafka-ready structure
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class Step(BaseModel):
    """Individual step in the plan"""
    id: str = Field(..., description="Unique identifier for the step")
    name: str = Field(..., description="Human-readable name of the step")
    description: str = Field(..., description="Description of what the step does")
    action: str = Field(..., description="Action type: initialize, load, transform, validate, save")
    config: Dict[str, Any] = Field(default_factory=dict, description="Step configuration (e.g., delays, timeouts)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "step1",
                "name": "Step 1: Initialize",
                "description": "Initialize the data processing pipeline",
                "action": "initialize",
                "config": {
                    "delay": 1.0
                }
            }
        }


class PlanMetadata(BaseModel):
    """Metadata about the plan"""
    version: str = Field(..., description="Schema version")
    author: Optional[str] = Field(None, description="Author of the plan")
    created: Optional[str] = Field(None, description="Creation date (ISO 8601)")
    schema_version: Optional[str] = Field(None, description="Schema version for Kafka compatibility")
    
    class Config:
        json_schema_extra = {
            "example": {
                "version": "1.0",
                "author": "Test User",
                "created": "2025-01-08",
                "schema_version": "1.0"
            }
        }


class Plan(BaseModel):
    """Complete plan schema - Kafka-ready structure"""
    name: str = Field(..., description="Name of the journey/plan")
    description: str = Field(..., description="Description of the plan")
    steps: List[Step] = Field(..., description="List of steps to execute")
    metadata: PlanMetadata = Field(..., description="Plan metadata")
    journey_id: Optional[str] = Field(None, description="Journey identifier for Kafka correlation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Sample Data Processing Journey",
                "description": "A complete example journey that processes data through multiple steps",
                "steps": [
                    {
                        "id": "step1",
                        "name": "Step 1: Initialize",
                        "description": "Initialize the data processing pipeline",
                        "action": "initialize",
                        "config": {"delay": 1.0}
                    }
                ],
                "metadata": {
                    "version": "1.0",
                    "author": "Test User",
                    "created": "2025-01-08"
                }
            }
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return self.model_dump(exclude_none=True)




