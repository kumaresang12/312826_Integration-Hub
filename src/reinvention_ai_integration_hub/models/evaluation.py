"""Evaluation models for context faithfulness and accuracy scoring."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EvaluationPhase(str, Enum):
    INDICATIVE = "indicative"
    REFINED = "refined"


class EvaluationStatus(str, Enum):
    PENDING = "pending"
    COMPLETE = "complete"
    FAILED = "failed"


class FaithfulnessResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Faithfulness score 0.0–1.0")
    reasoning: str = Field(..., description="Judge's reasoning for the score")
    verdict: str = Field(..., description="aids | impedes | neutral")


class AccuracyResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Accuracy score 0.0–1.0")
    reasoning: str = Field(..., description="Judge's reasoning for the score")
    issues: list[str] = Field(default_factory=list, description="List of specific issues found")


class EvaluationResult(BaseModel):
    chat_id: str
    phase: EvaluationPhase
    status: EvaluationStatus = EvaluationStatus.PENDING
    faithfulness: Optional[FaithfulnessResult] = None
    accuracy: Optional[AccuracyResult] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
