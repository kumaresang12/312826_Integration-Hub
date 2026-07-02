# Module — `tests/data`

_Domain hint: `Workflow/journey orchestration test fixtures`_

## Responsibility

Provides static JSON test fixture data for the test suite, including mock workflow definitions (collect-to-cash, proposal creation, medical device development, mainframe-to-cloud migration), journey creation payloads, and model request/response payloads. These fixtures support testing of workflow processing, prompt building, agent assignment, and journey creation flows. The module is isolated in the dependency graph, consumed directly by test files at runtime via file I/O rather than through imports.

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

See also: [Modules index](index.md) — every module in this run.
