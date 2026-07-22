# Module — `skills` (LLD)

The `skills` module holds markdown-based skill specifications and prompt engineering artifacts that configure the Integration Hub Journey Builder AI assistant across multiple operational modes. Unlike typical source modules, this directory exports no importable code—its public surface consists of eleven specification documents (`ask_mode.md`, `itsm_engineering.md`, `journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`, and others) plus two contract definitions: the `EXECUTION_PAYLOAD` JSON schema and the `agent_activity` SSE streaming protocol. Each markdown file prescribes system prompts, conversation rules, intent classification logic, and output formats that the runtime consumes to drive LLM agents and MCP tool orchestration for transformation journeys and ITSM incident resolution.

The module's zero fan-in and fan-out reflect its architectural role as a pure data artifact: it neither imports from nor is imported by any other module in the system. Instead, the runtime environment loads these skill definitions at startup to parameterize agent behavior, making this module a composition root for prompt configuration rather than code execution. The nine files within cover deterministic and non-deterministic journey builders, UMP (Reinvention AI) transformation guidance, and the planning orchestrator's SSE protocol—distinct skill variants that share the `EXECUTION_PAYLOAD` contract as a common output boundary.

For the complete file inventory and per-file purposes within `skills`, see the Codebase Guide entry for this module.

_Domain hint: `Enterprise AI assistant / LLM prompt engineering for transformation journeys, ITSM incident resolution, and MCP-based tool orchestration`_

## Responsibility

Contains markdown-based skill/prompt specifications that configure the Integration Hub Journey Builder AI assistant's behavior across different operational modes. It defines system prompts, conversation rules, execution models, intent classification, and output formats (notably the `EXECUTION_PAYLOAD` JSON contract) for variants like ASK mode, ITSM engineering incident resolution, deterministic and non-deterministic journey builders, UMP (Reinvention AI) transformation guidance, and the SSE `agent_activity` streaming protocol. This module is isolated in the code graph — it holds prompt/documentation artifacts rather than importable code, and is consumed externally by the runtime that loads these skill definitions to drive LLM agents and MCP tool orchestration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 11 symbol(s) |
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
- `EXECUTION_PAYLOAD`
- `agent_activity`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/ask_mode.md` | Defines the operational guidelines and behavior protocols for an AI assistant operating in ASK MO… | `ASK MODE system prompt`, `response guidelines`, `scope restrictions` |
| `skills/itsm_engineering.md` | This file defines the ITSM Engineering Journey skill for resolving ServiceNow incidents through s… | `ITSM Engineering Journey`, `EXECUTION_PAYLOAD`, `incident resolution workflow`, … (+4) |
| `skills/journey_builder.md` | Documents the Journey Builder skill specification, which orchestrates enterprise transformation,… | `EXECUTION_PAYLOAD`, `journey plan`, `context clarification questions`, … (+2) |
| `skills/nond_journey_builder.md` | Defines the non-deterministic Journey Builder skill variant for enterprise transformation plannin… | `nond_journey_builder skill definition`, `intent classification rules`, `EXECUTION_PAYLOAD JSON format`, … (+2) |
| `skills/nond_skills.md` | Defines the skill specifications and execution model for the Integration Hub Journey Builder, inc… | `discovery_conversation_skill`, `phase_naming_rules`, `journey_execution_model`, … (+1) |
| `skills/planning_orchestrator.md` | This file documents the SSE (Server-Sent Events) protocol used by the Integration Hub backend to… | `agent_activity`, `eventStatus`, `eventMessage`, … (+1) |
| `skills/skills.md` | This file serves as the comprehensive skill definition and documentation for the Integration Hub… | `journey plans with phases and steps`, `EXECUTION_PAYLOAD JSON`, `MCP tool calls`, … (+1) |
| `skills/ump_journey_builder.md` | This file defines the role, rules, and behavioral guidelines for a Reinvention AI Assistant that… | `Reinvention AI Assistant role definition`, `Enterprise transformation guidelines`, `Legacy modernization methodology`, … (+1) |
| `skills/ump_skills.md` | This file documents the UMP (Integration Hub Journey Builder) skill system, providing global inst… | `welcome messages`, `journey plans`, `execution mode assignments`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
