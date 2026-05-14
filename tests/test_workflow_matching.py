import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from reinvention_ai_integration_hub.agent_matching.llm_agent_matcher import (
    WorkflowStep,
    StepAgentMatch,
)
from reinvention_ai_integration_hub.models.agent_registry import AgentRegistry

WORKFLOW_FIXTURE_PATH = Path(__file__).resolve().parent.parent / "mock_c2c.json"


@pytest.fixture
def sample_agents():
    return [
        AgentRegistry(
            agent_id="analysis-agent",
            agent_name="Analysis Automation Agent",
            agent_type="framework",
            provider="langgraph",
            description="Focuses on analysis, automation, and optimisation of business workflows",
            skills=[
                {"name": "process_automation", "description": "Enhances automation across finance"},
                {"name": "data_analysis", "description": "Performs in-depth analysis of process inefficiencies"},
            ],
            tags=["automation", "analysis", "efficiency"],
            is_active=True,
        ),
        AgentRegistry(
            agent_id="documentation-agent",
            agent_name="Documentation Agent",
            agent_type="framework",
            provider="crewai",
            description="Specialises in proposal documentation and storytelling",
            skills=[{"name": "documentation", "description": "Creates tailored client documents"}],
            tags=["documentation", "story"],
            is_active=True,
        ),
    ]


@pytest.fixture
def sample_workflow_payload():
    raw = WORKFLOW_FIXTURE_PATH.read_text(encoding="utf-8")
    return json.loads(raw)


def test_workflow_step_from_dict_parses_correctly():
    payload = {
        "Phase": "Example",
        "Step No.": "Step: 1",
        "Step Name": "Sample step",
        "Description": "Perform targeted process optimisation",
        "Pre-Requisite": None,
    }

    step = WorkflowStep.from_dict(payload)

    assert step.phase == "Example"
    assert step.step_number == "Step: 1"
    assert step.name == "Sample step"
    assert "optimisation" in step.description


def test_workflow_step_from_dict_handles_missing_fields():
    payload = {
        "Phase": "Test",
        "Step Name": "Minimal step",
    }

    step = WorkflowStep.from_dict(payload)

    assert step.phase == "Test"
    assert step.name == "Minimal step"
    assert step.step_number == ""
    assert step.description == ""
    assert step.prerequisites is None


def test_step_agent_match_dataclass():
    step = WorkflowStep(
        phase="Test",
        phase_description="Test phase description",
        sub_phase="",
        sub_phase_description=None,
        step_number="Step: 1",
        name="Test step",
        description="Test description",
        prerequisites=None,
    )
    agent = AgentRegistry(
        agent_id="test-agent",
        agent_name="Test Agent",
        agent_type="framework",
        provider="langgraph",
        is_active=True,
    )

    match = StepAgentMatch(
        step=step,
        agent=agent,
        justification="Best match for testing",
    )

    assert match.step == step
    assert match.agent == agent
    assert match.justification == "Best match for testing"


def test_step_agent_match_with_no_agent():
    step = WorkflowStep(
        phase="Test",
        phase_description=None,
        sub_phase="",
        sub_phase_description=None,
        step_number="Step: 1",
        name="Unmatched step",
        description="No suitable agent",
        prerequisites=None,
    )

    match = StepAgentMatch(
        step=step,
        agent=None,
        justification="No agent found",
    )

    assert match.agent is None
    assert match.justification == "No agent found"


def test_workflow_payload_loads_all_steps(sample_workflow_payload):
    steps = [WorkflowStep.from_dict(step) for step in sample_workflow_payload]

    assert len(steps) == 12
    assert steps[0].phase == "Diagnose"
    assert steps[0].name == "Assess current collect-to-cash workflow"
    assert steps[-1].phase == "Stabilise"
    assert steps[-1].name == "Institutionalise continuous improvement"