# Module — `tests/data` (LLD)

The `tests/data` module is a leaf directory with zero fan-in and zero fan-out, serving exclusively as a repository of static JSON test fixtures. Its public surface consists of six files—`create_journey_payload.json`, `mock_c2c.json`, `mock_example_workflow.json`, `mock_negative_workflow.json`, `mock_prompt_builder_workflow.json`, and `test_payload.json`—each encoding sample workflows (collect-to-cash, proposal development, medical device scenarios, mainframe-to-cloud migration) or journey creation payloads that the test suite consumes. Because this module declares no collaborators and no other module depends on it programmatically, it represents pure test data with no coupling to production logic.

The absence of degraded files and the clearly scoped responsibility make this module straightforward to navigate: every artifact is a fixture, and tests elsewhere read these JSON documents by path rather than importing symbols. The domain hint confirms the focus on workflow and journey orchestration validation, meaning changes here ripple only through test assertions, not runtime behavior. For engineers verifying test coverage or adding new workflow scenarios, this module's isolation simplifies fixture management without risking layering violations.

Detailed file-by-file descriptions, including truncated purpose summaries for each JSON document, appear in the Codebase Guide entry for `tests/data`.

_Domain hint: `Test fixtures for workflow and journey orchestration`_

## Responsibility

Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, proposal development, medical device, mainframe-to-cloud migration), journey creation payloads, and GPT-4 model configuration payloads. These files provide input data for validating workflow processing, journey creation, and prompt builder functionality without depending on other modules.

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
| `tests/data/create_journey_payload.json` | Provides test fixture data as JSON representing a journey structure with planning and execution p… | — |
| `tests/data/mock_c2c.json` | This file provides mock JSON test data representing a complete collect-to-cash workflow. It defin… | — |
| `tests/data/mock_example_workflow.json` | Provides mock JSON data representing a 9-step workflow for proposal development and submission. T… | — |
| `tests/data/mock_negative_workflow.json` | This file provides mock JSON data representing a negative test workflow for medical device develo… | — |
| `tests/data/mock_prompt_builder_workflow.json` | Provides mock test data representing a complete prompt builder workflow configuration for a mainf… | — |
| `tests/data/test_payload.json` | Provides test data payload in JSON format containing GPT-4 model configuration parameters and wor… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
