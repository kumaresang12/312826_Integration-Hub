# Alembic Migrations Runbook

This folder contains database migrations for Integration Hub.

## What Is Here

- `../alembic.ini`: Alembic config entrypoint
- `./env.py`: Loads `DATABASE_URL` from environment and wires model metadata
- `./versions/`: Versioned migration scripts (`revision` chain)

## Prerequisites

1. Set `DATABASE_URL` in `.env` or environment.
2. Install dependencies (`alembic`, `sqlalchemy`, postgres driver).
3. Run commands from project root (where `alembic.ini` exists).

## Common Commands

### Show current DB revision
```bash
alembic current
```

### Show migration history
```bash
alembic history
```

### Generate a new migration after model changes
```bash
alembic revision --autogenerate -m "add workflow_ask_mode_config"
```

### Apply all pending migrations
```bash
alembic upgrade head
```

### Roll back one revision
```bash
alembic downgrade -1
```

### Roll back to a specific revision
```bash
alembic downgrade <revision_id>
```

## Standard Change Flow

1. Update ORM models (currently in `src/reinvention_ai_integration_hub/tenantconfig/database.py`).
2. Create migration:
   - `alembic revision --autogenerate -m "<short_description>"`
3. Review generated script in `migrations/versions/`:
   - Verify `upgrade()` is correct.
   - Verify `downgrade()` fully reverses `upgrade()`.
4. Apply locally:
   - `alembic upgrade head`
5. Validate state:
   - `alembic current`
6. Commit model + migration script together.

## Existing Database Bootstrap (First Time Only)

Use this only when the database already has the target schema and you need Alembic to start tracking from baseline without re-running DDL.

```bash
alembic stamp 0001
```

Then run:

```bash
alembic upgrade head
```

## Deployment Behavior in This Repo

- On app startup, migrations are executed via `_run_migrations()` in `src/reinvention_ai_integration_hub/app.py`.
- If migration fails, startup fails (application does not continue with partial schema).
- Post-deployment verification script:

```bash
python scripts/check_migration_state.py
```

## Troubleshooting

### `DATABASE_URL environment variable is required`
- Ensure `.env` exists and contains a valid `DATABASE_URL`.
- Ensure command is run from project root.

### `Target database is not up to date`
- Run: `alembic upgrade head`
- Re-check: `alembic current`

### Empty autogenerate output when you changed a model
- Confirm model is imported into metadata referenced by `migrations/env.py`.
- Confirm change was in mapped ORM columns, not only in Pydantic models.

## Team Rules

- Do not apply schema changes manually in DB.
- Every schema change must have a migration file in `migrations/versions/`.
- Every migration must include a working `downgrade()`.
