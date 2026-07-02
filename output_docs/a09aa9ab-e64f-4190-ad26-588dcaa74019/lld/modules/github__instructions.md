# Module — `.github/instructions` (LLD)

The `.github/instructions` directory operates as an isolated configuration artifact, holding repository-level guidance for AI assistants and automation agents. Its single public surface file, `coding.instructions.md`, encodes behavioral constraints—specifically, directing contributors and tooling to avoid generating extraneous documentation and to seek user clarification rather than assuming intent. With zero fan-in and zero fan-out, this module stands completely disconnected from the runtime dependency graph; it exists purely as metadata consumed by external tooling such as GitHub Copilot or other LLM-based workflows.

Because the module has no collaborators and no dependent modules, it imposes no coupling risk and cannot participate in layering violations or cyclic dependencies. The public surface is documentation-only, carrying no exported symbols, classes, or functions. For teams integrating AI-assisted development workflows, this module acts as a convention-enforcement checkpoint, shaping the behavior of agents before they touch application code. Readers seeking the full file listing and deeper context should consult the Codebase Guide entry for `.github/instructions`, which enumerates the single markdown file and its role in the developer tooling ecosystem.

_Domain hint: `developer tooling / AI assistant configuration`_

## Responsibility

Holds repository-level coding instructions for AI/automation agents working in this project. Specifically, the single file `coding.instructions.md` directs contributors (or AI assistants) to avoid generating extraneous documentation files and to request clarification from the user rather than making assumptions. This module is isolated in the dependency graph and serves purely as a configuration/guidance artifact consumed by tooling (e.g., GitHub Copilot instructions).

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `coding.instructions.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/instructions/coding.instructions.md` | This markdown file provides coding instructions to avoid creating documentation files and to seek… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
