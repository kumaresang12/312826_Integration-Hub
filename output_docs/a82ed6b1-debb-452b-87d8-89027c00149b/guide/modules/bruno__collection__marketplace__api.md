# Module — `bruno-collection/Marketplace API`

_Domain hint: `Marketplace API testing / secrets retrieval tooling`_

## Responsibility

Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDetails` query used to retrieve AWS Secrets Manager credentials (OAuth client configuration and API headers). This is an isolated tooling artifact intended for manual API exploration and testing rather than runtime code integration.

## Public surface

- `Marketplace API collection`
- `fetchSecretDetails`

## Collaborators

- `AWS Secrets Manager`
- `GraphQL endpoint`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | Defines a Postman collection for the Marketplace API, providing a GraphQL query interface to fetc… | `Marketplace API collection`, `fetchSecretDetails query` |

---

See also: [Modules index](index.md) — every module in this run.
