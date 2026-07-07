# Module — `bruno-collection/Marketplace API`

_Domain hint: `API testing / Marketplace integration and secrets management`_

## Responsibility

Provides a Postman collection for testing the Marketplace API, specifically a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details from AWS Secrets Manager via MCP (Model Context Protocol). This module is isolated from the rest of the codebase and serves as a standalone API testing artifact for developers or QA to exercise marketplace secret-fetching endpoints.

## Public surface

- `fetchSecretDetails`
- `fetchSecretDetails.success`
- `fetchSecretDetails.message`
- `fetchSecretDetails.data`

## Collaborators

- `AWS Secrets Manager (external)`
- `MCP GraphQL endpoint (external)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | Defines a Postman collection for testing the Marketplace API. Contains a GraphQL query that fetch… | `fetchSecretDetails`, `fetchSecretDetails.success`, `fetchSecretDetails.message`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
