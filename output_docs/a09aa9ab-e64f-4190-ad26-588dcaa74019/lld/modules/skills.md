# Module — `skills` (LLD)

The `skills` module is a zero-dependency collection of Markdown specifications that define the operating manuals, role boundaries, and interaction protocols for a suite of LLM-driven AI assistants. With fan-in and fan-out both at zero, it exists as pure declarative content—consumed at runtime by agent orchestrators rather than imported as code—isolating prompt engineering and workflow design from the rest of the codebase. Its public surface spans ten distinct artifacts, including ASK MODE role definitions, ITSM Engineering Journey automation, deterministic and non-deterministic Journey Builder variants, and the real-time SSE event specifications that govern agent lifecycle reporting.

Each file in `skills` documents a complete assistant configuration: scope boundaries, forbidden operations, multi-phase workflows (planning, execution, review), and structured output schemas such as `EXECUTION_PAYLOAD` JSON and creative_brief templates. The `planning_orchestrator.md` spec, for instance, prescribes when to emit SSE events during task lifecycle transitions, while `journey_builder.md` maps journey phases to MCP-powered tool chains like `tavily_search`, `fetch`, and `method_one_workflow`. This compositional approach allows skill definitions to reference external tools by name without coupling to their implementations, keeping the module isolated yet expressive.

Because this module carries no code-level collaborators, changes to prompt logic or workflow sequencing remain confined here—though downstream runtime behaviour depends entirely on how orchestration layers interpret these Markdown manuals. For a file-by-file breakdown of the nine specifications (including UMP/Reinvention variants and Integration Hub journeys), consult the **Codebase Guide entry** for `skills`.

_Domain hint: `Enterprise AI assistant configuration for transformation journeys, ITSM automation, and knowledge-based Q&A`_

## Responsibility

This module houses declarative Markdown skill specifications and prompt-style operating manuals for various AI assistant modes and journey-building capabilities. It defines the roles, scope boundaries, interaction protocols, workflow phases, and output formats (including EXECUTION_PAYLOAD JSON and SSE event schemas) for assistants such as ASK MODE, ITSM Engineering Journey, Journey Builder (deterministic and non-deterministic variants), UMP/Reinvention AI Assistants, and Integration Hub Journey Builder. It also documents the planning orchestrator's real-time event protocol and maps journey phases to MCP-powered tool chains (e.g., tavily_search, fetch, creative_brief, generateImageUrl, method_one_workflow). As an isolated module with no code-level fan-in or fan-out, it serves as configuration/documentation content consumed at runtime by LLM-driven agents rather than as importable code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 10 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
