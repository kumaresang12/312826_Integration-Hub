# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test`

_Domain hint: `AI/LLM integration testing (multi-tenant LLM proxy validation and performance benchmarking)`_

## Responsibility

Provides an integration/performance test suite for the `litellm_service`, exercising the LiteLLM client via both SDK and proxy connectors. Tests cover transcript summarization across multiple models, tenant-based access restrictions in a multi-tenant setup, rate-limiting/throttling behavior, and comparative performance metrics (execution time, token usage, success rates). Relies on the sibling `config` module for tenant and model configuration and drives the `client.client` interface to validate end-to-end service behavior.

## Public surface

- `PerformanceComparison`
- `MultiModelProxyTester`
- `TranscriptSummarizer`
- `TenantRestrictionTester`
- `run_throttling_test`
- `make_test_request`
- `main`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/__init__.py` | This is an empty __init__.py file that marks the test directory as a Python package, allowing tes… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testcomparisonsdkandproxy.py` | This test file compares performance between LiteLLM SDK and proxy connectors by running multiple… | `PerformanceComparison`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testdifferentmodelusingproxy.py` | This file tests multiple AI models through a LiteLLM proxy by running transcript summarization te… | `MultiModelProxyTester`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testsummarizer.py` | This file provides a command-line tool and class for summarizing transcripts using LiteLLM. It su… | `TranscriptSummarizer`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testtenantrestrictions.py` | Test file for validating tenant-based model access restrictions in a multi-tenant environment. It… | `TenantRestrictionTester`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testthrottling.py` | This file is a test module for verifying rate limiting and throttling behavior of the LiteLLM ser… | `print_header`, `print_test_info`, `make_test_request`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
