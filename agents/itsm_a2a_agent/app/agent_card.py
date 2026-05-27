"""A2A Protocol Agent Card definition using A2A SDK."""

from a2a.types import (
    AgentCard,
    AgentSkill,
    AgentCapabilities,
    AgentInterface,
    AgentProvider,
)
from google.protobuf import json_format
from .config import settings


def build_agent_card() -> AgentCard:
    """Build A2A agent card using SDK."""
    return AgentCard(
        name=settings.agent_name,
        description="ServiceNow incident analysis and operational resolution agent with human-in-the-loop workflow",
        version=settings.agent_version,
        provider=AgentProvider(
            organization="Integration Hub",
        ),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="http+json",
                url=f"http://localhost:{settings.agent_port}/a2a",
            )
        ],
        capabilities=AgentCapabilities(
            streaming=False,
            push_notifications=False,
        ),
        skills=[
            AgentSkill(
                id="incident-retrieval",
                name="Incident Retrieval",
                description="Retrieve ServiceNow incident details by incident number",
                input_modes=["text"],
                output_modes=["text", "data"],
                examples=[
                    "Get incident INC0010001",
                    "Retrieve incident INC0012345",
                    "Fetch details for INC0099999",
                ],
            ),
            AgentSkill(
                id="incident-analysis",
                name="Incident Analysis",
                description="Analyze and summarize incident with Knowledge Base article context",
                input_modes=["text"],
                output_modes=["text", "data"],
                examples=[
                    "Analyze incident INC0010001",
                    "Summarize incident with KB articles",
                ],
            ),
            AgentSkill(
                id="resolution-proposal",
                name="Resolution Proposal",
                description="Propose operational fix strategy for incident resolution",
                input_modes=["text"],
                output_modes=["text", "data"],
                examples=[
                    "Propose fix for incident INC0010001",
                    "Generate resolution plan",
                ],
            ),
        ],
    )


# Export agent card as dict for backward compatibility
AGENT_CARD = json_format.MessageToDict(
    build_agent_card(),
    preserving_proto_field_name=False,
    use_integers_for_enums=False,
)
