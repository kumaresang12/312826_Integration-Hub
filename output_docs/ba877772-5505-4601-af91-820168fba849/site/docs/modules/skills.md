# Module — `skills`

_Domain hint: `Enterprise AI assistant orchestration — prompt/skill specifications for a Journey Builder platform driving multi-phase transformation, modernization, and ITSM remediation workflows`_

## Responsibility

This module contains markdown-based skill specifications and prompt instructions that define the behavior, workflows, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder system. It codifies operational rules for conversational agents including enterprise knowledge Q&A (`ask_mode`), ITSM incident remediation (`itsm_engineering`), and multiple variants of journey-planning assistants (`journey_builder`, `nond_journey_builder`, `ump_journey_builder`, plus corresponding skill catalogs `skills`, `nond_skills`, `ump_skills`). It also documents the SSE event protocol (`planning_orchestrator`) used for real-time backend-to-frontend streaming. The module is isolated in the dependency graph (no code fan-in/out), functioning as a standalone prompt/specification library consumed at runtime by LLM agents rather than imported by other code modules.

## Public surface

- `ASK MODE instructions`
- `ITSM Engineering Journey Skill`
- `Journey AI Assistant skill`
- `nond_journey_builder skill configuration`
- `Journey Builder skill`
- `EXECUTION_PAYLOAD`
- `SSE agent_activity events`
- `journey_design_patterns`
- `execution_modes`
- `tool_specifications`
- `phase_naming_rules`

## Collaborators

- `ServiceNow API`
- `GitHub API`
- `MCP tools (tavily_search, fetch, creative_brief, generateImageUrl)`
- `LiteLLM MCP runtime`
- `backend agent registry`
- `Integration Hub backend (SSE consumer)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Defines operational instructions for an Enterprise Knowledge Assistant's ASK MODE, specifying how… | `ASK MODE instructions`, `context-based answer protocol`, `scope refusal message`, … (+1) |
| `skills/itsm_engineering.md` | Defines the ITSM Engineering Journey Skill, which provides a structured 5-phase workflow for reso… | `ITSM Engineering Journey Skill`, `5-phase resolution workflow`, `EXECUTION_PAYLOAD`, … (+2) |
| `skills/journey_builder.md` | Defines the Journey AI Assistant skill specification for orchestrating complex enterprise transfo… | `Journey AI Assistant skill`, `EXECUTION_PAYLOAD`, `journey plan structure`, … (+3) |
| `skills/nond_journey_builder.md` | Defines a non-deterministic skill specification for an AI assistant that guides enterprise transf… | `nond_journey_builder skill configuration`, `EXECUTION_PAYLOAD JSON format`, `welcome greeting interface`, … (+1) |
| `skills/nond_skills.md` | Defines global skills instructions for the Journey Builder, specifying how to conduct discovery c… | `journey plan with contextually relevant phases`, `EXECUTION_PAYLOAD JSON`, `Execution_Mode`, … (+3) |
| `skills/planning_orchestrator.md` | Defines the SSE (Server-Sent Events) protocol specification for real-time communication between t… | `agent_activity events`, `content events`, `eventStatus`, … (+2) |
| `skills/skills.md` | Defines the Journey Builder skill specification for orchestrating multi-phase research workflows.… | `Journey Builder skill`, `EXECUTION_PAYLOAD`, `journey plan structure`, … (+2) |
| `skills/ump_journey_builder.md` | Defines a conversational AI assistant framework that guides users through enterprise transformati… | `intent classification`, `clarifying questions`, `journey plans with steps`, … (+4) |
| `skills/ump_skills.md` | Documents the complete set of skills, tools, and operational guidelines for the Integration Hub J… | `journey_design_patterns`, `execution_modes`, `tool_specifications`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
