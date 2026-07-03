# Module — `skills`

_Domain hint: `Enterprise AI assistant / agent orchestration — Integration Hub Journey Builder, ITSM automation, and enterprise transformation planning`_

## Responsibility

This module contains markdown-based skill specification and prompt documents that define the behavior, rules, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder platform. It houses declarative specs for multiple assistant personas including ASK MODE (enterprise Q&A), ITSM Engineering (ServiceNow incident resolution), Journey Builder variants (deterministic, non-deterministic, UMP/Reinvention), a planning orchestrator SSE protocol reference, and general skills documentation. Each file prescribes conversation rules, intent classification, MCP tool usage, execution modes (plan-only vs execute), phase/step formatting, EXECUTION_PAYLOAD JSON contracts, and human-in-the-loop approval gates. The module is isolated in the dependency graph — it provides prompt/skill assets rather than importable code, likely consumed at runtime by an external agent framework not represented in the graph.

## Public surface

- `ask_mode.md`
- `itsm_engineering.md`
- `journey_builder.md`
- `nond_journey_builder.md`
- `nond_skills.md`
- `planning_orchestrator.md`
- `skills.md`
- `ump_journey_builder.md`
- `ump_skills.md`
- `EXECUTION_PAYLOAD`
- `agent_activity SSE event`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Defines the operational guidelines and behavior protocols for an AI assistant operating in ASK MO… | `ASK MODE system prompt`, `response guidelines`, `scope restrictions` |
| `skills/itsm_engineering.md` | Defines the complete workflow, rules, and step-by-step execution payload structure for the ITSM E… | `ITSM resolution journey plan`, `EXECUTION_PAYLOAD JSON`, `code fixes via pull request`, … (+2) |
| `skills/journey_builder.md` | Documents the Journey AI Assistant skill specification for orchestrating multi-phase enterprise t… | `Journey AI Assistant skill`, `EXECUTION_PAYLOAD`, `journey plan format`, … (+2) |
| `skills/nond_journey_builder.md` | Defines the non-deterministic Journey Builder skill variant for enterprise transformation plannin… | `nond_journey_builder skill definition`, `intent classification rules`, `EXECUTION_PAYLOAD JSON format`, … (+2) |
| `skills/nond_skills.md` | Defines the skill specifications and execution model for the Integration Hub Journey Builder, inc… | `discovery_conversation_skill`, `phase_naming_rules`, `journey_execution_model`, … (+1) |
| `skills/planning_orchestrator.md` | This file documents the SSE (Server-Sent Events) protocol used by the Integration Hub backend to… | `agent_activity`, `eventStatus`, `eventMessage`, … (+1) |
| `skills/skills.md` | This file serves as the comprehensive skill definition and documentation for the Integration Hub… | `journey plans with phases and steps`, `EXECUTION_PAYLOAD JSON`, `MCP tool calls`, … (+1) |
| `skills/ump_journey_builder.md` | This file serves as a specification document for a Reinvention AI Assistant that guides users thr… | `journey_plan`, `clarifying_questions`, `decline_response`, … (+1) |
| `skills/ump_skills.md` | This file documents the UMP (Integration Hub Journey Builder) skill system, providing global inst… | `welcome messages`, `journey plans`, `execution mode assignments`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
