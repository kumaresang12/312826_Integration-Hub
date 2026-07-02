# Module — `bruno-collection/Marketplace API`

_Domain hint: `API testing / secrets management for a marketplace platform`_

## Responsibility

Provides a Postman collection artifact for testing and documenting the Marketplace API, specifically containing a GraphQL query (`fetchSecretDetails`) that retrieves secret details from AWS Secrets Manager via the Model Context Protocol (MCP). This module is isolated within the codebase and serves as a standalone API testing/documentation resource rather than executable application code.

## Public surface

- `fetchSecretDetails`

## Collaborators

- `AWS Secrets Manager`
- `MCP`
- `GraphQL`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | Defines a Postman collection for the Marketplace API, providing a GraphQL query endpoint to fetch… | `fetchSecretDetails` |

---

See also: [Modules index](index.md) — every module in this run.
