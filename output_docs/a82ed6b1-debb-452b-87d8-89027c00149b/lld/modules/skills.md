# Module — `skills` (LLD)

The `skills` module is a pure prompt-engineering artifact with zero fan-in and zero fan-out: it houses nine markdown documents that configure AI assistant behavior but remain untouched by the rest of the codebase. Its public surface exports eleven discrete concepts — system prompts like `ASK MODE system prompt` and `Journey AI Assistant system prompt`, plus structured data contracts such as `EXECUTION_PAYLOAD`, `journey_plan_with_phases`, and `agent_activity_SSE_events` — all of which exist as prose specifications rather than importable code. The module partitions responsibilities across operational modes: `ask_mode.md` constrains Q&A to enterprise knowledge bases, `itsm_engineering.md` orchestrates ServiceNow ticket resolution workflows, and three journey builder variants (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`) plus their skill catalogs define transformation planning phase conventions and tool execution patterns.

Because the substrate shows no collaborators and no dependent modules, this module functions as a read-only resource consumed by runtime prompt loaders external to the analyzed dependency graph. The isolation is intentional: these documents encode domain rules — Method One workflow steps, MCP tool chains, SSE event protocols — that must remain editable by prompt engineers without triggering recompilation. The `planning_orchestrator.md` file documents the SSE lifecycle contract, ensuring that any consumer of `agent_activity_SSE_events` understands the expected event sequence for agent planning phases.

For the complete file inventory and per-file purpose statements, consult the Codebase Guide entry for `skills`, which enumerates all nine markdown documents and their individual responsibilities within the prompt catalog.

_Domain hint: `Enterprise AI assistant prompt engineering for transformation journey planning, ITSM automation, and knowledge-base Q&A`_

## Responsibility

This module is a catalog of markdown-based system prompts and skill definitions that configure the behavior of various AI assistant modes and journey builders. It contains prompt specifications for distinct operational modes — ASK MODE for constrained Q&A over enterprise knowledge bases (`ask_mode.md`), ITSM engineering workflows for ServiceNow ticket resolution (`itsm_engineering.md`), and multiple journey builder variants (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`) for enterprise transformation planning. It also provides skill catalogs and rulebooks (`skills.md`, `nond_skills.md`, `ump_skills.md`) defining phase naming conventions, tool execution patterns, and the shared `EXECUTION_PAYLOAD` JSON contract, plus a `planning_orchestrator.md` documenting SSE event protocols for agent activity lifecycle. As an isolated module in the dependency graph, these files are consumed externally (likely loaded at runtime as prompts) rather than importing or being imported by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 11 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ASK MODE system prompt`
- `ITSM Engineering Journey skill prompt`
- `Journey AI Assistant system prompt`
- `Reinvention AI Assistant`
- `Journey Builder AI system prompt`
- `EXECUTION_PAYLOAD`
- `journey_plan_with_phases`
- `step_assignments`
- `MCP_tool_chains`
- `agent_activity_SSE_events`
- `Method_One_workflow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Defines the system prompt and behavioral rules for ASK MODE, where the AI assistant answers quest… | `ASK MODE system prompt`, `direct answers from context`, `scope refusal messages`, … (+1) |
| `skills/itsm_engineering.md` | This markdown file serves as a system prompt definition for an ITSM Engineering Journey skill. It… | `ITSM Engineering Journey skill prompt`, `5-phase journey workflow`, `EXECUTION_PAYLOAD JSON format`, … (+1) |
| `skills/journey_builder.md` | Defines the system prompt and orchestration rules for the Journey AI Assistant, which guides user… | `Journey AI Assistant system prompt`, `journey plans with phases and steps`, `EXECUTION_PAYLOAD JSON`, … (+1) |
| `skills/nond_journey_builder.md` | Defines the system prompt and workflow for the Reinvention AI Assistant, which guides enterprise… | `Reinvention AI Assistant`, `journey plans`, `EXECUTION_PAYLOAD`, … (+1) |
| `skills/nond_skills.md` | This file serves as a comprehensive reference document defining all available skills, tools, and… | `journey_plan_with_phases`, `step_assignments`, `execution_payload_JSON`, … (+7) |
| `skills/planning_orchestrator.md` | Documents the SSE (Server-Sent Events) protocol specification for agent activity lifecycle commun… | `agent_activity_SSE_events`, `eventStatus_labels`, `eventMessage_labels`, … (+1) |
| `skills/skills.md` | This markdown file serves as the definitive skills catalog and rulebook for the Integration Hub J… | `journey_plan_with_phases`, `step_assignments`, `execution_payload_JSON`, … (+1) |
| `skills/ump_journey_builder.md` | This file serves as a comprehensive instruction set for an AI Assistant that guides users through… | `journey_plan_json`, `clarifying_questions`, `EXECUTION_PAYLOAD`, … (+1) |
| `skills/ump_skills.md` | This file defines the system prompt and skill set for a Journey Builder AI that designs multi-pha… | `journey_plan`, `execution_mode`, `tool_chain`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
