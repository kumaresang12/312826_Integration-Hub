# Module — `skills`

_Domain hint: `Enterprise AI Assistant configuration for Integration Hub / Journey Builder — covering ITSM incident resolution, enterprise transformation journey planning, and knowledge-base Q&A`_

## Responsibility

This module is a collection of Markdown-based prompt/configuration documents that define the system prompts, operational rules, output schemas, and behavioral guidelines for various AI Assistant personas within an enterprise Integration Hub / Journey Builder platform. It covers multiple assistant modes — an Ask Mode knowledge assistant, an ITSM Engineering assistant for ServiceNow incident resolution, several Journey Builder variants (deterministic, non-deterministic, UMP) for enterprise transformation planning, and a planning orchestrator SSE event protocol spec. The module is isolated (no code dependencies in the graph); it functions as declarative specification content consumed at runtime by assistant/agent infrastructure to shape LLM behavior, tool invocation, phase/step planning, and EXECUTION_PAYLOAD formatting.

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
- `EXECUTION_PAYLOAD JSON schema`
- `journey plan (phases/steps) format`
- `tavily_search`
- `fetch`
- `creative_brief`
- `generateImageUrl`
- `agent_activity SSE event schema`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | This markdown file defines the system prompt and operational guidelines for an Enterprise Knowled… | `ASK MODE operational rules`, `Direct answer format`, `Scope refusal message`, … (+1) |
| `skills/itsm_engineering.md` | Defines the system prompt and operational rules for an ITSM Engineering AI Assistant. This assist… | `ITSM Engineering AI Assistant system prompt`, `EXECUTION_PAYLOAD JSON schema`, `ITSM resolution journey plan format` |
| `skills/journey_builder.md` | This markdown file serves as a configuration/prompt document that defines the behavior and capabi… | `Journey AI Assistant system prompt`, `EXECUTION_PAYLOAD JSON schema`, `Journey plan structure (phases and steps)`, … (+2) |
| `skills/nond_journey_builder.md` | This file serves as a configuration document defining the system prompt, operational rules, and o… | `Journey plan with phases and steps`, `EXECUTION_PAYLOAD JSON format`, `Context gathering questions`, … (+1) |
| `skills/nond_skills.md` | This file serves as comprehensive documentation for the Integration Hub Journey Builder, defining… | `tavily_search`, `fetch`, `creative_brief`, … (+4) |
| `skills/planning_orchestrator.md` | Defines the event protocol schema and lifecycle for Server-Sent Events (SSE) emitted by the Integ… | `agent_activity`, `eventStatus`, `eventMessage`, … (+1) |
| `skills/skills.md` | This file serves as a global instruction document for Journey Builder skills, establishing rules… | `journey plans with phases/steps`, `execution payload JSON`, `tool call results` |
| `skills/ump_journey_builder.md` | Defines the role, scope, and conversational rules for a Reinvention AI Assistant that guides user… | `journey plans with phases and steps`, `clarifying questions`, `JSON-formatted questions` |
| `skills/ump_skills.md` | This file serves as a configuration and instruction document for the Integration Hub Journey Buil… | `tavily_search`, `fetch`, `creative_brief`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
