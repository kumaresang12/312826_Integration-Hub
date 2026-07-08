# Data Explorer

A small **read-only** web app to browse the tables of **Enterprise Memory** (`em`
schema), the **Common Policy Engine** (`policy` schema) and **Cognee upstream**
(`public` schema) that all live in the shared `cognee_db` Postgres.

It shows, for every table:

- the **rows** (paginated `SELECT *`),
- the **columns & keys** (PK / FK annotations, types, nullability, defaults),
- an auto-generated **ER diagram** built from the live foreign keys, and
- a curated **dataflow diagram** of how records move across EM → CPE → Cognee.

It is a separate application (own port) and, like the other services, runs on the
**host** — it is intentionally *not* containerised.

## Safety

- Every pooled connection is pinned `default_transaction_read_only = on` with a
  bounded `statement_timeout`, so the app cannot mutate data or hang.
- Only the schemas in `EXPLORER_SCHEMAS` are reachable; table/column identifiers
  are validated against live catalog introspection before use, then quoted.
- Row responses are capped by `EXPLORER_MAX_ROW_LIMIT`.

## Run (host, venv)

```powershell
cd C:\Projects\Reinv.AI\IH\CogneeIH\312826_Integration-Hub\Data-Explorer
pip install -r requirements.txt
python start_server.py
```

Then open http://localhost:8098

Requires only the **infra** Postgres to be up (`Cognee-Service/start-cognee-infra.ps1`).

## Configuration (env / `.env`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `EXPLORER_HOST` | `0.0.0.0` | bind host |
| `EXPLORER_PORT` | `8098` | bind port |
| `EXPLORER_DB_DSN` | `postgresql://postgres:postgres123@localhost:5432/cognee_db` | shared Postgres |
| `EXPLORER_SCHEMAS` | `em,policy,public` | comma list of schemas to expose |
| `EXPLORER_MAX_ROW_LIMIT` | `500` | hard cap per data request |
| `EXPLORER_DEFAULT_ROW_LIMIT` | `50` | default page size |

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/schemas` | exposed schemas + table counts |
| GET | `/api/tables/{schema}` | tables in a schema (kind, est. rows) |
| GET | `/api/tables/{schema}/{table}/columns` | columns with PK/FK metadata |
| GET | `/api/tables/{schema}/{table}/rows?limit=&offset=` | paginated rows |
| GET | `/api/relationships?schemas=em,policy` | FK edges + PK nodes (ER source) |
| GET | `/api/dataflow` | curated cross-service dataflow (Mermaid) |
| GET | `/health` | health check |

## Notes

- The ER diagram reflects **real** foreign keys only. The cross-schema soft link
  `em.em_alerts.definition_id → policy.policy_templates.policy_id` is not a DB
  constraint (different schemas / services), so it appears in the **Dataflow**
  view rather than the auto ER.
- Table row counts in the sidebar are fast planner estimates (`pg_class.reltuples`);
  the data grid shows exact rows for the current page.
