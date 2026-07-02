# Module — `.github/instructions` (LLD)

The `.github/instructions` directory houses configuration metadata consumed by AI-assisted development tooling rather than runtime application code. With zero fan-in and zero fan-out, this module sits entirely outside the dependency graph, serving as guidance for GitHub Copilot and similar assistants rather than exposing a public surface to other modules. Its sole responsibility is articulating behavioral constraints—most notably a prohibition on unsolicited documentation generation and a mandate that assistants request clarification when requirements are ambiguous.

Because the module declares no exported symbols and collaborates with no other parts of the codebase, it functions purely as a policy artifact. The single file `coding.instructions.md` encodes these directives in natural language, making the module's surface area effectively zero from a static analysis perspective. Developers modifying assistant behavior will edit this instruction set directly; no other module imports or invokes its contents.

For the complete file manifest and additional context on how this module integrates into the broader repository structure, consult the **Codebase Guide** entry for `.github/instructions`.

_Domain hint: `developer tooling / AI assistant configuration`_

## Responsibility

Provides AI assistant coding instructions for the repository, specifying behavioral guidelines such as avoiding unsolicited documentation generation and requiring clarification over assumption when requirements are ambiguous. This module is isolated with no code-level dependencies and serves as configuration/guidance metadata consumed by AI tooling (e.g., GitHub Copilot).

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
| `.github/instructions/coding.instructions.md` | This file provides coding guidelines for AI assistants, instructing them to avoid generating docu… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
