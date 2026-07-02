# Module — `.github/instructions` (LLD)

The `.github/instructions` module is a zero-dependency leaf that exposes a single public surface file, `coding.instructions.md`, serving as a static repository of contributor conventions. Its responsibility centers on governance metadata rather than executable logic: the Markdown content specifies practices like avoiding implementation-detail documentation and mandating requirement clarification before work begins, intended for consumption by GitHub Copilot or similar tooling that parses `.github/instructions` directories. With fan-in and fan-out both at zero, this module stands entirely isolated from the codebase's runtime dependency graph, which is appropriate for non-code assets that influence developer behavior rather than system behavior.

The module's single-file public surface means reviewers can treat `coding.instructions.md` as the sole artifact defining the contract with tooling or human contributors. No collaborators exist because no other module imports or references these instructions programmatically; the coupling occurs outside the static analysis boundary, through IDE integrations or workflow automation that read Markdown files by convention. This isolation simplifies change management—updates to coding standards require no coordination with dependent modules—but also implies that enforcement relies entirely on tooling observance rather than compile-time or runtime guarantees.

For the complete file inventory and additional context, consult the **Codebase Guide** entry for `.github/instructions`, which enumerates the module's contents and links each file to its detailed purpose statement.

_Domain hint: `Repository governance / contributor guidelines`_

## Responsibility

Houses contributor-facing coding instructions in Markdown form, specifying conventions such as avoiding creation of documentation about implementation changes and requiring clarification before making assumptions about requirements. This module is isolated with no code dependencies and serves as guidance metadata (likely consumed by GitHub Copilot or similar tooling that reads `.github/instructions`).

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
| `.github/instructions/coding.instructions.md` | This Markdown file provides coding instructions for contributors, specifically directing them to… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
