from __future__ import annotations

import json
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, ValidationError, model_validator


class _ExecutionPayloadAgentRef(BaseModel):
    model_config = ConfigDict(extra="allow")

    agentId: str | None = None


class _ExecutionPayloadSecondaryAgentRef(_ExecutionPayloadAgentRef):
    score: float | None = None


class _ExecutionPayloadToolMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    tool_name: str = Field(..., min_length=1)
    tool_chain: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_tool_chain(self) -> "_ExecutionPayloadToolMetadata":
        if any(not str(tool_name).strip() for tool_name in self.tool_chain):
            raise ValueError("toolMetadata.tool_chain must not contain empty tool names")
        return self


class _ExecutionPayloadStep(BaseModel):
    model_config = ConfigDict(extra="allow")

    phase: str | None = None
    step_number: str = Field(..., validation_alias=AliasChoices("stepNumber"))
    step_name: str = Field(..., validation_alias=AliasChoices("stepName", "step_name"))
    step_description: str | None = Field(
        None,
        validation_alias=AliasChoices("stepDescription", "step_description", "description"),
    )
    justification: str | None = None
    depends_on: list[str] = Field(default_factory=list, validation_alias=AliasChoices("dependsOn"))
    is_parallelizable: bool | None = Field(
        None,
        validation_alias=AliasChoices("isParallelizable"),
    )
    primary_agent: _ExecutionPayloadAgentRef | None = Field(
        None,
        validation_alias=AliasChoices("primaryAgent", "agentMetadata"),
    )
    secondary_agents: list[_ExecutionPayloadSecondaryAgentRef] = Field(
        default_factory=list,
        validation_alias=AliasChoices("secondaryAgents"),
    )
    tool_metadata: _ExecutionPayloadToolMetadata | None = Field(
        None,
        validation_alias=AliasChoices("toolMetadata"),
    )

    @model_validator(mode="after")
    def _validate_step_fields(self) -> "_ExecutionPayloadStep":
        if not self.step_number.strip():
            raise ValueError("stepNumber must not be empty")
        if not self.step_name.strip():
            raise ValueError("stepName must not be empty")
        return self


class _ExecutionPayloadModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    strategy: str | None = None
    model: str | None = None
    matches: list[_ExecutionPayloadStep] = Field(default_factory=list)
    unassigned: list[_ExecutionPayloadStep] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_steps_present(self) -> "_ExecutionPayloadModel":
        if not self.matches and not self.unassigned:
            raise ValueError("execution payload must contain at least one step")
        return self


class ExecutionPayloadValidator:
    """Validate generated execution payload JSON and structure."""

    def validate(self, payload: dict[str, Any]) -> tuple[bool, list[str]]:
        try:
            _ExecutionPayloadModel.model_validate(payload)
            return True, []
        except ValidationError as exc:
            return False, self._summarize_validation_error(exc)

    def ensure_valid(self, payload: dict[str, Any]) -> dict[str, Any]:
        is_valid, errors = self.validate(payload)
        if not is_valid:
            raise ValueError("; ".join(errors))
        return payload

    def parse_and_validate(self, raw_json: str) -> dict[str, Any]:
        try:
            payload = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid execution payload JSON syntax: {exc.msg}") from exc

        if not isinstance(payload, dict):
            raise ValueError("Execution payload must be a JSON object")

        return self.ensure_valid(payload)

    @staticmethod
    def _summarize_validation_error(exc: ValidationError) -> list[str]:
        return [
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        ]