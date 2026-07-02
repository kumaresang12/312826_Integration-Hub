# Module — `skills`

_Domain hint: `Enterprise AI assistant configuration for transformation journeys, ITSM automation, and knowledge-based Q&A`_

## Responsibility

This module houses declarative Markdown skill specifications and prompt-style operating manuals for various AI assistant modes and journey-building capabilities. It defines the roles, scope boundaries, interaction protocols, workflow phases, and output formats (including EXECUTION_PAYLOAD JSON and SSE event schemas) for assistants such as ASK MODE, ITSM Engineering Journey, Journey Builder (deterministic and non-deterministic variants), UMP/Reinvention AI Assistants, and Integration Hub Journey Builder. It also documents the planning orchestrator's real-time event protocol and maps journey phases to MCP-powered tool chains (e.g., tavily_search, fetch, creative_brief, generateImageUrl, method_one_workflow). As an isolated module with no code-level fan-in or fan-out, it serves as configuration/documentation content consumed at runtime by LLM-driven agents rather than as importable code.

## Public surface

- `ASK MODE role definition`
- `ITSM Engineering Journey Skill`
- `journey_builder skill`
- `Reinvention AI Assistant`
- `Journey Builder Skill`
- `SSE event specifications`
- `EXECUTION_PAYLOAD`
- `method_one_workflow`
- `creative_brief`
- `tool chain definitions`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Defines the operational guidelines, rules, and response format for an Enterprise Knowledge Assist… | `ASK MODE role definition`, `context-based answering rules`, `scope refusal protocol`, … (+1) |
| `skills/itsm_engineering.md` | Documentation file defining the ITSM Engineering Journey Skill, which automates ServiceNow incide… | `ITSM Engineering Journey Skill`, `resolution plan`, `code fixes`, … (+3) |
| `skills/journey_builder.md` | Defines the Journey AI Assistant skill specification for designing and executing enterprise trans… | `journey_builder skill`, `EXECUTION_PAYLOAD`, `journey plans` |
| `skills/nond_journey_builder.md` | Defines the Reinvention AI Assistant skill specification for non-deterministic journey building,… | `Reinvention AI Assistant`, `Journey Builder`, `Transformation Roadmap Generator` |
| `skills/nond_skills.md` | Documentation file specifying the Journey Builder Skill, which enables LLMs to design and execute… | `Journey Builder Skill`, `EXECUTION_PAYLOAD`, `journey plan structure`, … (+2) |
| `skills/planning_orchestrator.md` | Defines the real-time event protocol for agent activity lifecycle, specifying when and what Serve… | `SSE event specifications`, `eventStatus labels`, `eventMessage fixed values`, … (+1) |
| `skills/skills.md` | This file defines global instructions and skills for the Integration Hub Journey Builder, enablin… | `journey plan (phases/steps)`, `EXECUTION_PAYLOAD JSON`, `step execution results`, … (+2) |
| `skills/ump_journey_builder.md` | Defines the role, operational rules, and behavior of a Reinvention AI Assistant specialized in en… | `journey plans`, `clarifying questions`, `scope decline responses`, … (+3) |
| `skills/ump_skills.md` | Defines skill configurations for Integration Hub Journey Builder, specifying MCP-powered tools an… | `journey plan structure`, `Execution_Mode assignments`, `tool chain definitions`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
