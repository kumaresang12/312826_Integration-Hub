# Module — `skills` (LLD)

The `skills` directory holds nine Markdown specification documents that define execution contracts and behavioral prompts for the Integration Hub Journey Builder AI assistant, covering deterministic orchestration modes (`journey_builder`, `ump_journey_builder`), non-deterministic planning (`nond_journey_builder`), direct Q&A (`ask_mode`), and domain-specific automation like ITSM incident resolution (`itsm_engineering`). The public surface exposes twelve distinct protocol elements—mode instructions, skill definitions, the `EXECUTION_PAYLOAD` contract, the SSE event protocol, and MCP tool references such as `tavily_search`, `llm_translation`, and `generateImageUrl`—that the runtime assistant consumes when routing requests and streaming agent activity back to the frontend via `planning_orchestrator.md`.

This module exhibits zero fan-in and zero fan-out: it has no collaborators and no dependent modules in the code graph, functioning strictly as a prompt and configuration asset library read at runtime rather than imported by other modules. The isolation means changes to skill specifications or tool bindings propagate only through the assistant's prompt-loading path, not through compile-time dependencies, which simplifies iteration on assistant behavior but requires careful attention to the contracts documented in each `.md` file. The absence of degraded files confirms that all nine specifications remain aligned with the codebase's documentation standards.

For a complete file listing and individual file purposes within `skills`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Enterprise transformation journey planning / AI assistant skill definitions for an Integration Hub`_

## Responsibility

This module is a collection of Markdown skill specification documents that define the behavioral prompts, protocols, and execution contracts for an Integration Hub Journey Builder AI assistant. It covers multiple operating modes — direct Q&A (`ask_mode`), deterministic MCP-orchestrated journey planning (`journey_builder`, `ump_journey_builder`), non-deterministic planning (`nond_journey_builder`), and domain-specific automation like ITSM incident resolution (`itsm_engineering`) — along with reference documentation for available MCP tools (`nond_skills`, `ump_skills`, `skills`) and the Server-Sent Events streaming protocol (`planning_orchestrator`) used to surface agent activity to the frontend. The module is isolated in the code graph (no imports in/out), functioning as a prompt/configuration asset library consumed at runtime by the assistant.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 12 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ASK MODE instructions`
- `ITSM Engineering Journey skill`
- `Journey AI Assistant skill`
- `nond_journey_builder skill`
- `ump_journey_builder skill`
- `EXECUTION_PAYLOAD`
- `SSE event protocol`
- `tavily_search`
- `fetch`
- `creative_brief`
- `generateImageUrl`
- `llm_translation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Documentation file defining ASK MODE behavior for an Enterprise Knowledge Assistant. Specifies ho… | `ASK MODE instructions`, `direct answer guidelines`, `scope refusal behavior` |
| `skills/itsm_engineering.md` | This file defines the ITSM Engineering Journey skill, which automates the resolution of ServiceNo… | `ITSM Engineering Journey skill`, `EXECUTION_PAYLOAD JSON` |
| `skills/journey_builder.md` | Defines the Journey AI Assistant skill specification for orchestrating enterprise transformation… | `Journey AI Assistant skill`, `EXECUTION_PAYLOAD`, `journey plan structure`, … (+3) |
| `skills/nond_journey_builder.md` | This file defines the Reinvention AI Assistant skill for non-deterministic journey planning in en… | `nond_journey_builder skill`, `EXECUTION_PAYLOAD`, `welcome message`, … (+1) |
| `skills/nond_skills.md` | This file documents the available skills and tool capabilities for the Journey Builder system, de… | `tavily_search`, `fetch`, `creative_brief`, … (+3) |
| `skills/planning_orchestrator.md` | Documents the Server-Sent Events (SSE) protocol used by the Integration Hub backend to stream rea… | `SSE event protocol`, `eventStatus`, `eventMessage`, … (+1) |
| `skills/skills.md` | Documents the complete skill system and protocols for the Integration Hub Journey Builder, defini… | `journey plans`, `EXECUTION_PAYLOAD`, `MCP tool calls`, … (+2) |
| `skills/ump_journey_builder.md` | This file defines a skill for enterprise transformation and reinvention journey planning. It guid… | `ump_journey_builder skill`, `indicative journey plan`, `refined journey plan`, … (+3) |
| `skills/ump_skills.md` | This file serves as the central skills and instructions reference for the Integration Hub Journey… | `journey plan structure`, `Execution_Mode`, `Tool_Chain`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
