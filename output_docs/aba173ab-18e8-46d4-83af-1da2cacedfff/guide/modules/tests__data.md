# Module — `tests/data`

_Domain hint: `Workflow/journey orchestration test fixtures`_

## Responsibility

Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processing logic. Fixtures cover a range of scenarios including journey creation, collect-to-cash phases, proposal workflows, medical device development lifecycles, mainframe migration steps, and agent-matching payloads. This module is isolated in the dependency graph and functions purely as test data.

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

See also: [Modules index](index.md) — every module in this run.
