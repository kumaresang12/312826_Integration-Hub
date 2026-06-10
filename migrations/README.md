# Migrations — Developer Guide

## How Alembic Works (Important)

Alembic tracks which migrations have already been applied in a table called
`alembic_version` inside the target database. Each migration runs **exactly once
per database** — it is never re-run on subsequent deployments.

```
DB alembic_version = (empty)  →  alembic upgrade head  →  runs 0001 + 0002
DB alembic_version = 0001     →  alembic upgrade head  →  runs 0002 only
DB alembic_version = 0002     →  alembic upgrade head  →  runs nothing (already current)
```

Each migration file is linked to the next via `down_revision`, forming a chain:

```
0001 (baseline schema)  →  0002 (seed data)  →  0003 (next change) ...
```

---

## Migration Types

### Type 1 — Schema change (ALTER TABLE / CREATE TABLE)

Triggered when you add, remove, or change a column/table in the ORM model.

`--autogenerate` compares the ORM model against the live DB and writes the
`upgrade()` / `downgrade()` body automatically. It only generates **DDL** —
never INSERT / UPDATE / DELETE.

| ORM change | What autogenerate produces |
|---|---|
| Add a `Column` | `op.add_column(...)` |
| Remove a `Column` | `op.drop_column(...)` |
| Change column type | `op.alter_column(...)` |
| New model class | `op.create_table(...)` |
| Remove model class | `op.drop_table(...)` |
| Add `Index` | `op.create_index(...)` |

### Type 2 — Data / seed change (INSERT / UPDATE)

Used when you need to push new or updated data to the database (e.g., new
agents, updated URLs, new tenant config). `--autogenerate` does not apply here.
You create a blank revision and write the SQL manually.

---

## Where To Run Commands

Run all commands from the project root directory:

```
312826_Integration-Hub/   ← must be here (contains alembic.ini)
```

---

## Required Environment Variables

| Variable | Required for | Example | Purpose |
|---|---|---|---|
| `DATABASE_URL` | All migrations | `postgresql://user:pass@host:5432/db` | Target database connection |
| `APP_ENV` | Seed migrations only | `dev01` | Selects env-specific seed data folder |

Valid `APP_ENV` values: `dev01`, `devops11` (uses dev01 data), `demo01`, `demo02`, `uat01`, `perf01`

---

## Workflow 1 — Schema Change (ORM model updated)

**Step 1.** Update the ORM model in:
`src/reinvention_ai_integration_hub/tenantconfig/database.py`

**Step 2.** Generate the migration file:
```bash
alembic revision --autogenerate -m "short description of change"
```
This creates one new file in `migrations/versions/`. Review it:
- `upgrade()` should contain the expected `op.add_column` / `op.alter_column` etc.
- `downgrade()` should correctly reverse it.

**Step 3.** If the schema change also needs a data backfill, add it manually
inside the same `upgrade()` after the DDL:
```python
def upgrade() -> None:
    op.add_column("ih_tenant_configs",
        sa.Column("new_field", sa.String(100), nullable=True)
    )
    # Manual data backfill (written by developer):
    bind = op.get_bind()
    bind.execute(sa.text(
        "UPDATE ih_tenant_configs SET new_field = 'default' WHERE new_field IS NULL"
    ))
```

**Step 4.** Apply to local DB- Note: This should be run if you need sync the local DB with ORM changes else skip it. dont run on deployed DB
```bash
export DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/integration_hub
export APP_ENV=dev01
alembic upgrade head
```

---

## Workflow 2 — Seed / Data Change (no schema change)

Use this when agent URLs, tenant configs, or other data need updating in an
existing database. Since `0002` is already applied, a new revision is required.

**Step 1.** Update the relevant seed JSON file(s) in `migrations/seed_data/<env>/`.

**Step 2.** Create a blank revision:
```bash
alembic revision -m "update agent urls for demo01"
```
This creates one new blank file. Write the upsert in `upgrade()` manually
(follow the same pattern as `0002`).

**Step 3.** Apply: Note: This should be run if you need sync the local DB with ORM changes else skip it. dont run on deployed DB
```bash
export DATABASE_URL=postgresql://...
export APP_ENV=demo01
alembic upgrade head
```

> **Note:** Simply editing a seed JSON file has no effect on the database until
> a new migration revision is created and applied.

---

## Common Commands

```bash
# Apply all pending migrations
alembic upgrade head

# Roll back one migration
alembic downgrade -1

# Roll back to a specific revision
alembic downgrade 0001

# Check current applied revision in the DB
alembic current

# Show full migration history
alembic history --verbose

# Preview SQL without applying (offline mode)
alembic upgrade head --sql
```

---

## Env-Specific Seed Data

Seed data for each environment lives in `migrations/seed_data/<env>/`:

```
migrations/seed_data/
  dev01/
    tenant_configs.json    ← active dev01 data
    agents.json
  devops11/                ← aliased to dev01 in migration code (no separate files)
  demo01/
    tenant_configs.json    ← replace TODO_ placeholders before deploying
    agents.json
  demo02/
    tenant_configs.json
    agents.json
  uat01/
    tenant_configs.json
    agents.json
  perf01/
    tenant_configs.json
    agents.json
```

Fields with `TODO_<ENV>_*` placeholders must be filled in before running
migrations against that environment. Key fields to update per env:

| Field | Location |
|---|---|
| `litellm_proxy_url` | `tenant_configs.json` |
| `litellm_api_key` | `tenant_configs.json` |
| `url` | `agents.json` (each agent) |
| `agent_card.url` / `documentationUrl` | `agents.json` |
| `runtime.http_config.base_url` | `agents.json` |
| `runtime.http_config.auth.api_key` | `agents.json` |

**Adding a new environment:** create a new subfolder under `migrations/seed_data/`
with `tenant_configs.json` and `agents.json` matching the schema of the `dev01/`
files, then add it to `_VALID_ENVS` in `0002` (or the latest seed migration).
