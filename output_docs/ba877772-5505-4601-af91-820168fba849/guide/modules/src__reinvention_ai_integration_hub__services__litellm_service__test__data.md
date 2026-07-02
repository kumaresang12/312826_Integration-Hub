# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

_Domain hint: `Test fixtures for LLM-based transcript/summarization services`_

## Responsibility

Holds static test fixture data (sample transcript text files) used by the litellm_service test suite. Contains `sample_transcript.txt` (a Q1 planning meeting transcript) and `testdata1.txt` (a customer service banking call transcript) to exercise transcript processing and summarization logic. This directory is isolated in the dependency graph as it exports no code symbols.

## Public surface

- `sample_transcript.txt`
- `testdata1.txt`

## Collaborators

- `litellm_service tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt` | This file serves as test fixture data containing a sample meeting transcript of a Q1 planning ses… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt` | Provides sample customer service call transcript data for testing the litellm service. Contains a… | — |

---

See also: [Modules index](index.md) — every module in this run.
