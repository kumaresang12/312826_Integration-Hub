from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    TIMESTAMP,
    create_engine,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import declarative_base, sessionmaker

from reinvention_ai_integration_hub.models.planning import Plan, Workflow, WorkflowType

Base = declarative_base()


class WorkflowORM(Base):
    __tablename__ = "workflows"

    id = Column(String(64), primary_key=True)
    tenant_id = Column(String(100), nullable=False)
    goal = Column(Text, nullable=False)
    state = Column(String(50), nullable=False)
    workflow_type = Column(String(50), nullable=False, default="STANDARD")
    plan = Column(JSONB, nullable=True)
    pending_questions_xml = Column(Text, nullable=True)
    clarification_answers = Column(Text, nullable=True)
    tool_call_log = Column(JSONB, nullable=False)
    retry_count = Column(Integer, nullable=False, default=0)
    clarification_round = Column(Integer, nullable=False, default=0)
    execution_payload = Column(JSONB, nullable=True)
    source_code = Column(JSONB, nullable=True)
    gwp_task_type = Column(String(50), nullable=True)
    created_at = Column(TIMESTAMP, nullable=False)
    updated_at = Column(TIMESTAMP, nullable=False)


class SQLAlchemyWorkflowRepository:
    """Postgres-backed Workflow repository using SQLAlchemy ORM.

    It reads `DATABASE_URL` from the environment if `db_url` not provided.
    """

    def __init__(self, db_url: Optional[str] = None):
        db_url = db_url or os.environ.get("DATABASE_URL")
        if not db_url:
            raise RuntimeError(
                "DATABASE_URL must be set for SQLAlchemyWorkflowRepository"
            )
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def save(self, workflow: Workflow) -> None:
        session = self.Session()
        try:
            obj = session.get(WorkflowORM, workflow.id)
            now = datetime.utcnow()

            def _serialize(v):
                if v is None:
                    return None
                if isinstance(v, datetime):
                    return v.isoformat()
                if isinstance(v, dict):
                    return {k: _serialize(val) for k, val in v.items()}
                if isinstance(v, list):
                    return [_serialize(i) for i in v]
                # pydantic BaseModel -> dict
                try:
                    from pydantic import BaseModel

                    if isinstance(v, BaseModel):
                        return _serialize(v.model_dump())
                except Exception:
                    pass
                return v

            payload = workflow.model_dump()
            payload_serialized = _serialize(payload)
            plan_obj = payload_serialized.get("plan")
            exec_payload_obj = payload_serialized.get("execution_payload")

            _workflow_type_val = (
                workflow.workflow_type.value
                if hasattr(workflow.workflow_type, "value")
                else str(workflow.workflow_type)
            )

            if obj is None:
                obj = WorkflowORM(
                    id=workflow.id,
                    tenant_id=workflow.tenant_id,
                    goal=workflow.goal,
                    state=(
                        workflow.state.value
                        if hasattr(workflow.state, "value")
                        else str(workflow.state)
                    ),
                    workflow_type=_workflow_type_val,
                    plan=plan_obj,
                    pending_questions_xml=workflow.pending_questions_xml,
                    clarification_answers=workflow.clarification_answers,
                    tool_call_log=workflow.tool_call_log,
                    retry_count=workflow.retry_count,
                    clarification_round=workflow.clarification_round,
                    execution_payload=exec_payload_obj,
                    source_code=payload_serialized.get("source_code"),
                    gwp_task_type=workflow.gwp_task_type,
                    created_at=workflow.created_at,
                    updated_at=workflow.updated_at or now,
                )
                session.add(obj)
            else:
                obj.tenant_id = workflow.tenant_id
                obj.goal = workflow.goal
                obj.state = (
                    workflow.state.value
                    if hasattr(workflow.state, "value")
                    else str(workflow.state)
                )
                obj.workflow_type = _workflow_type_val
                obj.plan = plan_obj
                obj.pending_questions_xml = workflow.pending_questions_xml
                obj.clarification_answers = workflow.clarification_answers
                obj.tool_call_log = workflow.tool_call_log
                obj.retry_count = workflow.retry_count
                obj.clarification_round = workflow.clarification_round
                obj.execution_payload = exec_payload_obj
                obj.source_code = payload_serialized.get("source_code")
                obj.gwp_task_type = workflow.gwp_task_type
                obj.updated_at = workflow.updated_at or now
            session.commit()
        finally:
            session.close()

    def get(self, workflow_id: str) -> Workflow | None:
        session = self.Session()
        try:
            obj = session.get(WorkflowORM, workflow_id)
            if obj is None:
                return None
            plan = None
            if obj.plan is not None:
                try:
                    plan = Plan.model_validate(obj.plan)
                except Exception:
                    plan = (
                        Plan.model_validate(obj.plan) if obj.plan is not None else None
                    )
            wf = Workflow.model_validate(
                {
                    "id": obj.id,
                    "tenant_id": obj.tenant_id,
                    "goal": obj.goal,
                    "state": obj.state,
                    "workflow_type": getattr(obj, "workflow_type", None) or WorkflowType.STANDARD,
                    "plan": obj.plan,
                    "pending_questions_xml": obj.pending_questions_xml,
                    "clarification_answers": obj.clarification_answers,
                    "tool_call_log": obj.tool_call_log or [],
                    "retry_count": obj.retry_count or 0,
                    "clarification_round": obj.clarification_round or 0,
                    "execution_payload": obj.execution_payload,
                    "source_code": getattr(obj, "source_code", None),
                    "gwp_task_type": getattr(obj, "gwp_task_type", None),
                    "created_at": obj.created_at,
                    "updated_at": obj.updated_at,
                }
            )
            return wf
        finally:
            session.close()
