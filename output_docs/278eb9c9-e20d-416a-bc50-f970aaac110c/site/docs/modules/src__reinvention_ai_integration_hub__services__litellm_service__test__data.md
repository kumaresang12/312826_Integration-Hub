# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

_Domain hint: `Test fixtures for LLM/transcript-processing services`_

## Responsibility

Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q1 planning meeting transcript (`sample_transcript.txt`) and a bank customer service PIN-change transcript (`testdata1.txt`) that serve as inputs for exercising transcript-processing and LLM-integration behaviors. This module is isolated in the dependency graph with no fan-in or fan-out at the code level — it is consumed by test files as file-based fixtures.

## Public surface

- `sample_transcript.txt`
- `testdata1.txt`

## Collaborators

- `litellm_service/test`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt` | This file contains sample meeting transcript data used for testing purposes. It provides a realis… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt` | This is a test data file containing a sample customer service transcript between a bank represent… | — |

---

See also: [Modules index](index.md) — every module in this run.
