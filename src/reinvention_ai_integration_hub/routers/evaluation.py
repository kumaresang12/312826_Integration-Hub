"""Evaluation result endpoint."""

import logging

from fastapi import APIRouter, HTTPException

from models.evaluation import EvaluationResult
from services.evaluation_service import get_evaluation_result

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/evaluations", tags=["evaluation"])


@router.get("/{chat_id}", response_model=EvaluationResult)
async def get_evaluation(chat_id: str):
    """
    Poll for evaluation results for a given chat session.

    Returns:
    - 200 with status="pending" while scores are being computed.
    - 200 with status="complete" and both scores once done.
    - 200 with status="failed" and an error message if evaluation failed.
    - 404 if no evaluation has been triggered for this chat_id.
    """
    result = get_evaluation_result(chat_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No evaluation found for chat_id '{chat_id}'. "
                   "Evaluation is triggered automatically after a journey is generated.",
        )
    return result
