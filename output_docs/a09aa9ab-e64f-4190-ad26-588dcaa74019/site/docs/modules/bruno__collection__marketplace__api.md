# Module — `bruno-collection/Marketplace API`

_Domain hint: `Marketplace API testing / secrets management integration`_

## Responsibility

Provides a Bruno/Postman collection artifact for manually testing the Marketplace API, specifically a GraphQL `fetchSecretDetails` query that retrieves AWS Secrets Manager secret details for a given contribution ID via MCP. This module is isolated in the codebase graph and serves as standalone API testing and documentation tooling rather than runtime code.

## Public surface

- `fetchSecretDetails`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | This file defines a Postman collection for the Marketplace API, containing a GraphQL request that… | `fetchSecretDetails` |

---

See also: [Modules index](index.md) — every module in this run.
