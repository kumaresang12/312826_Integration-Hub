# Module — `tests/data` (LLD)

The `tests/data` directory is a zero-dependency leaf module that holds six static JSON fixtures representing diverse workflow and journey orchestration scenarios. Its public surface consists entirely of data files—`mock_c2c.json`, `mock_example_workflow.json`, `mock_negative_workflow.json`, `mock_prompt_builder_workflow.json`, `create_journey_payload.json`, and `test_payload.json`—each encoding multi-phase business processes ranging from collect-to-cash and proposal development to mainframe modernization and medical device launch. With zero fan-in and zero fan-out, this module participates in no code-level coupling; test suites consume these payloads directly by file path rather than through import statements.

Because the fixtures are read by tests in adjacent modules, changes here propagate implicitly through test expectations rather than explicit dependency edges. This isolation simplifies fixture evolution but requires discipline to keep payload schemas aligned with the production code under test. The variety of workflows—spanning financial operations, engineering proposals, and legacy system migrations—suggests the test suite exercises agent matching, prompt building, and journey creation logic across a broad domain surface.

For the complete file inventory and individual fixture purposes, consult the **Codebase Guide** entry for `tests/data`.

_Domain hint: `test fixtures for workflow/journey orchestration and agent matching`_

## Responsibility

Holds static JSON fixture data used by the test suite. Provides mock payloads representing workflows (collect-to-cash, proposal development, medical device launch, mainframe modernization), journey creation payloads, and agent matching test data. These fixtures support unit and integration tests for journey creation, workflow processing, prompt building, and agent selection logic. The module is isolated with no code imports.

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
| `tests/data/create_journey_payload.json` | This file serves as test data containing a JSON payload that defines a two-phase migration journe… | — |
| `tests/data/mock_c2c.json` | Provides mock test data representing a collect-to-cash workflow structured across four phases (Di… | — |
| `tests/data/mock_example_workflow.json` | This file provides mock workflow data representing a proposal development process. It defines a m… | — |
| `tests/data/mock_negative_workflow.json` | Provides mock workflow data representing a medical device development and launch process, includi… | — |
| `tests/data/mock_prompt_builder_workflow.json` | This file provides mock workflow configuration data for testing a mainframe modernization process… | — |
| `tests/data/test_payload.json` | Provides test data in JSON format for validating agent matching logic, skill definitions, and met… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
