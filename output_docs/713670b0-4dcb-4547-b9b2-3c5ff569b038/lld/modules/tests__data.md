# Module — `tests/data` (LLD)

The `tests/data` directory is a leaf module in the truest sense: zero fan-in, zero fan-out, no programmatic collaborators. Its six JSON files—`mock_c2c.json`, `mock_example_workflow.json`, `mock_negative_workflow.json`, `mock_prompt_builder_workflow.json`, `create_journey_payload.json`, and `test_payload.json`—serve as static fixtures for the test suite, loaded at runtime via file I/O rather than imported as Python modules. This isolation is deliberate; the test data is consumable by any test file without introducing coupling to the module graph, though it also means changes to fixture structure propagate silently rather than through typed interfaces.

The public surface is entirely data, not code: each JSON defines a complete workflow scenario (collect-to-cash, medical device development, mainframe-to-cloud migration) or payload (journey creation, model request/response). Tests exercising workflow processing, prompt building, and agent assignment logic depend on these files remaining stable and representative of production shapes. Because the fixtures are not degraded and cover a breadth of domains, they provide a reasonable corpus for validating end-to-end flows, though the lack of programmatic versioning means schema drift between tests and runtime code must be caught by assertion failures rather than compile-time checks.

For the list of all six fixture files and their individual purposes, consult the Codebase Guide entry for `tests/data`.

_Domain hint: `Workflow/journey orchestration test fixtures`_

## Responsibility

Provides static JSON test fixture data for the test suite, including mock workflow definitions (collect-to-cash, proposal creation, medical device development, mainframe-to-cloud migration), journey creation payloads, and model request/response payloads. These fixtures support testing of workflow processing, prompt building, agent assignment, and journey creation flows. The module is isolated in the dependency graph, consumed directly by test files at runtime via file I/O rather than through imports.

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
| `tests/data/create_journey_payload.json` | This is a test data file containing a JSON payload for creating a journey with two phases (Planni… | — |
| `tests/data/mock_c2c.json` | Mock JSON data file defining a collect-to-cash workflow structure with 12 sequential steps organi… | — |
| `tests/data/mock_example_workflow.json` | This JSON data file defines a mock example workflow consisting of 9 sequential steps for creating… | — |
| `tests/data/mock_negative_workflow.json` | This JSON data file defines a mock negative workflow scenario for medical device development. It… | — |
| `tests/data/mock_prompt_builder_workflow.json` | This is a test fixture JSON file defining a mock prompt builder workflow for mainframe-to-cloud m… | — |
| `tests/data/test_payload.json` | This is a test data file containing a JSON payload that represents a GPT-4 model request with wor… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
