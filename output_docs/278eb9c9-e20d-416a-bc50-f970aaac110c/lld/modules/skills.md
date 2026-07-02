# Module — `skills` (LLD)

The `skills` directory houses nine Markdown documents that configure distinct AI assistant personas for an enterprise Integration Hub and Journey Builder platform. These files define system prompts, JSON output schemas (notably the `EXECUTION_PAYLOAD` format and multi-phase journey plan structure), and behavioral rules for personas spanning knowledge Q&A (`ask_mode.md`), ServiceNow incident resolution (`itsm_engineering.md`), and several journey-planning variants (deterministic `journey_builder.md`, non-deterministic `nond_journey_builder.md`, UMP-specific `ump_journey_builder.md`). The module exhibits zero fan-in and zero fan-out — it holds no code dependencies and no other module imports it — positioning it as a pure content artifact consumed at runtime by the assistant orchestration layer.

Because `skills` is a leaf module in the dependency graph, changes to prompt structure or schema definitions remain isolated from compile-time coupling, though they directly shape LLM behavior and tool invocation sequences across all assistant modes. The public surface enumerates twelve exported prompt files and four key schema/format definitions (`EXECUTION_PAYLOAD JSON schema`, `journey plan (phases/steps) format`, `tavily_search`), signaling that downstream runtime components will parse these documents to instantiate assistant context. The absence of code collaborators underscores the module's role as declarative specification rather than executable logic.

For the complete file listing and per-file purpose summaries within `skills`, see the **Codebase Guide** entry for this module.

_Domain hint: `Enterprise AI Assistant configuration for Integration Hub / Journey Builder — covering ITSM incident resolution, enterprise transformation journey planning, and knowledge-base Q&A`_

## Responsibility

This module is a collection of Markdown-based prompt/configuration documents that define the system prompts, operational rules, output schemas, and behavioral guidelines for various AI Assistant personas within an enterprise Integration Hub / Journey Builder platform. It covers multiple assistant modes — an Ask Mode knowledge assistant, an ITSM Engineering assistant for ServiceNow incident resolution, several Journey Builder variants (deterministic, non-deterministic, UMP) for enterprise transformation planning, and a planning orchestrator SSE event protocol spec. The module is isolated (no code dependencies in the graph); it functions as declarative specification content consumed at runtime by assistant/agent infrastructure to shape LLM behavior, tool invocation, phase/step planning, and EXECUTION_PAYLOAD formatting.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 16 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
