"""Policy execution HTTP route."""
from __future__ import annotations

from fastapi import APIRouter

from ..evaluate import evaluate_request
from ..models import EvaluateRequest, EvaluateResponse

router = APIRouter(prefix="/v1", tags=["evaluate"])


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate(payload: EvaluateRequest) -> EvaluateResponse:
    return await evaluate_request(payload)
