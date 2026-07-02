# Module — `tests/data` (LLD)

The `tests/data` directory operates as a pure leaf module with zero fan-in and zero fan-out, serving exclusively as a repository of static JSON test fixtures that exercise workflow and journey processing logic without introducing runtime dependencies. Its public surface comprises six JSON files—`create_journey_payload.json`, `mock_c2c.json`, `mock_example_workflow.json`, `mock_negative_workflow.json`, `mock_prompt_builder_workflow.json`, and `test_payload.json`—each modeling distinct scenarios ranging from collect-to-cash phases and proposal workflows to medical device lifecycles and mainframe migration sequences. No other module depends on `tests/data`, and it in turn depends on nothing, which is the expected isolation pattern for test fixtures.

This absence of collaborators makes the module trivial to reason about during reviews: changes here cannot propagate compile-time or runtime breakage into production code, though test suite coverage may shift if fixtures are removed or renamed. The fixture inventory spans both positive and negative test cases—`mock_negative_workflow.json` explicitly validates error-handling paths—and the `test_payload.json` file introduces a complex nested structure suitable for stress-testing agent-matching logic. Readers needing to add new scenarios or modify existing payloads will find no layering constraints to navigate.

For a complete file-by-file breakdown of each fixture's structure and the scenarios it supports, consult the **Codebase Guide** entry for `tests/data`, which enumerates all six JSON files and their individual purposes within the test harness.

_Domain hint: `Workflow/journey orchestration test fixtures`_

## Responsibility

Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processing logic. Fixtures cover a range of scenarios including journey creation, collect-to-cash phases, proposal workflows, medical device development lifecycles, mainframe migration steps, and agent-matching payloads. This module is isolated in the dependency graph and functions purely as test data.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_journey_payload.json`
- `mock_c2c.json`
- `mock_example_workflow.json`
- `mock_negative_workflow.json`
- `mock_prompt_builder_workflow.json`
- `test_payload.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/data/create_journey_payload.json` | Provides test fixture data representing a journey payload with two workflow steps: migration plan… | — |
| `tests/data/mock_c2c.json` | Provides mock data for a collect-to-cash workflow containing twelve steps organized across four p… | — |
| `tests/data/mock_example_workflow.json` | Provides mock JSON data representing a complete proposal workflow with nine sequential steps, fro… | — |
| `tests/data/mock_negative_workflow.json` | This file provides test fixture data representing a medical device development workflow with eigh… | — |
| `tests/data/mock_prompt_builder_workflow.json` | Provides test fixture data defining a complete mainframe migration workflow with six sequential s… | — |
| `tests/data/test_payload.json` | Provides test data containing a complex nested JSON structure for testing agent matching and work… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
