# Module — `skills` (LLD)

The `skills` directory serves as a **prompt library** that codifies the behavior, workflow structure, and output contracts for multiple AI assistant modes in the Journey Builder platform. It defines how conversational agents should handle enterprise knowledge queries (`ask_mode.md`), ITSM incident remediation (`itsm_engineering.md`), and several variants of journey-planning workflows (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`), each paired with a corresponding skill catalog. The module also documents the SSE event protocol (`planning_orchestrator.md`) that streams real-time `agent_activity` events from the Integration Hub backend to frontend clients, establishing the `EXECUTION_PAYLOAD` schema and phase-level orchestration rules.

Because this module has **zero fan-in and zero fan-out**, it sits completely isolated in the dependency graph—no other module imports or references it statically. Instead, the LiteLLM MCP runtime and backend agent registry consume these markdown specifications at execution time, injecting them as system prompts. The public surface consists of eleven prompt artifacts: instruction sets like `ASK MODE instructions` and `ITSM Engineering Journey Skill`, plus typed contracts like `execution_modes`, `tool_specifications`, and `journey_design_patterns`. Collaborators are external APIs (ServiceNow, GitHub) and MCP tools (`tavily_search`, `fetch`, `creative_brief`, `generateImageUrl`) that the agents invoke under these prompt rules, not code dependencies.

For the complete file listing and per-file responsibilities inside `skills`, see the **Codebase Guide** entry for this module.

_Domain hint: `Enterprise AI assistant orchestration — prompt/skill specifications for a Journey Builder platform driving multi-phase transformation, modernization, and ITSM remediation workflows`_

## Responsibility

This module contains markdown-based skill specifications and prompt instructions that define the behavior, workflows, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder system. It codifies operational rules for conversational agents including enterprise knowledge Q&A (`ask_mode`), ITSM incident remediation (`itsm_engineering`), and multiple variants of journey-planning assistants (`journey_builder`, `nond_journey_builder`, `ump_journey_builder`, plus corresponding skill catalogs `skills`, `nond_skills`, `ump_skills`). It also documents the SSE event protocol (`planning_orchestrator`) used for real-time backend-to-frontend streaming. The module is isolated in the dependency graph (no code fan-in/out), functioning as a standalone prompt/specification library consumed at runtime by LLM agents rather than imported by other code modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 11 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
