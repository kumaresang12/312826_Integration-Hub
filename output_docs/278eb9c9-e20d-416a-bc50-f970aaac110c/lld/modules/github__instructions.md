# Module — `.github/instructions` (LLD)

The `.github/instructions` module is a zero-fan-in, zero-fan-out leaf with no public surface and no collaborators, serving purely as a configuration anchor for GitHub Copilot behavior within the repository. Its sole file, `coding.instructions.md`, enforces constraints on AI-assisted workflows—specifically prohibiting unsolicited documentation generation and requiring clarification when requirements are ambiguous. This module does not export symbols or interact with the runtime system; it exists outside the build graph entirely.

Because it carries no programmatic responsibilities, `.github/instructions` offers no methods, classes, or functions for other modules to depend on. The absence of fan-in confirms that no code references this directory, and the lack of fan-out means it makes no calls into the codebase. From a design perspective, this isolation is deliberate: the module configures developer tooling without coupling to application logic. Readers should treat it as metadata rather than a functional component.

For a complete file inventory and additional context on how this configuration integrates with the repository's AI-assisted development workflow, consult the Codebase Guide entry for `.github/instructions`.

_Domain hint: `developer tooling / AI assistant configuration`_

## Responsibility

Holds GitHub Copilot instruction files that configure AI coding assistant behavior for the repository, specifically prohibiting automatic creation of documentation or .md files about implementation changes and mandating clarification requests when requirements are ambiguous.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 0 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/instructions/coding.instructions.md` | This file provides GitHub Copilot coding instructions that prohibit automatic creation of documen… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
