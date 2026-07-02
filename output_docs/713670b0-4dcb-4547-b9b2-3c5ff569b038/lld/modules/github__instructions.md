# Module — `.github/instructions` (LLD)

The `.github/instructions` module holds project-level coding guidelines for contributors and AI assistants, living outside the runtime codebase with zero fan-in and zero fan-out. Its sole public artifact, `coding.instructions.md`, specifies practices such as avoiding unsolicited documentation file creation and requiring clarification before making implementation assumptions. Because this module carries no code dependencies and no dependents, it functions purely as a reference document—its influence on the system is human-mediated rather than structural.

From an architectural perspective, this is a leaf module in the truest sense: no module imports it, and it imports nothing. The isolation is intentional; the guidelines shape developer behavior without coupling to any compilation or runtime path. This means changes to `coding.instructions.md` ripple through the codebase only when engineers internalize and apply its rules, not through static analysis or build-time enforcement.

For a complete file inventory and further context on this module's role in the contributor workflow, see the **Codebase Guide** entry for `.github/instructions`.

_Domain hint: `developer tooling / contributor guidelines`_

## Responsibility

Holds project-level coding instructions for contributors and AI assistants, specifying practices such as avoiding unsolicited documentation file creation and requiring clarification before making implementation assumptions. This module is isolated with no code dependencies and functions purely as a guidance document.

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
| `.github/instructions/coding.instructions.md` | This file provides coding guidelines instructing developers to avoid creating documentation files… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
