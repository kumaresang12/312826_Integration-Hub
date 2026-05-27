"""ServiceNow data models."""

from datetime import datetime
from typing import Optional, Union, Any
from pydantic import BaseModel, field_validator


class Incident(BaseModel):
    """ServiceNow incident model."""
    
    number: str
    short_description: str
    description: Optional[str] = None
    priority: str
    state: str
    assigned_to: Optional[str] = None
    sys_created_on: str
    sys_updated_on: str
    sys_id: Optional[str] = None
    
    @field_validator('assigned_to', mode='before')
    @classmethod
    def extract_display_value(cls, v: Any) -> Optional[str]:
        """Extract display_value from ServiceNow reference fields."""
        if v is None:
            return None
        if isinstance(v, dict):
            return v.get('display_value') or v.get('value')
        return str(v)


class KBArticle(BaseModel):
    """ServiceNow Knowledge Base article."""
    
    number: str
    short_description: str
    text: str
    wiki: Optional[str] = None
    sys_id: Optional[str] = None


class SimilarIncident(BaseModel):
    """Similar resolved incident."""
    
    number: str
    short_description: str
    description: Optional[str] = None
    resolution_notes: Optional[str] = None
    state: str
