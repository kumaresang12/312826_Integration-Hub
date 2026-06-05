# Alembic Quick Guide

This folder contains database migrations for Integration Hub.

## Files

- `alembic.ini`: Alembic config entrypoint
- `migrations/env.py`: Reads `DATABASE_URL` and loads model metadata
- `migrations/versions/`: Migration files

## One-Time Local Setup

1. Start local Postgres:

```bash
docker compose -f docker-compose-temporal-local.yml up -d 
```

2. Set DB connection string in the env
```
DATABASE_URL="postgresql://ih_user:ih_pass@localhost:5434/integration-hub"
```

3. Apply current schema to local DB:

```bash
alembic upgrade head
```

## Create a New Migration

1. Change ORM model(s), usually in:
   `src/reinvention_ai_integration_hub/tenantconfig/database.py`

2. Generate migration:

```bash
alembic revision --autogenerate -m "short_description_of_the_change"
```

3. Review generated file in `migrations/versions/`:
- check `upgrade()` has expected changes
- check `downgrade()` properly reverts

4. Apply migration locally:

```bash
alembic upgrade head
```

5. Verify:

```bash
alembic current
```

6. Commit both model change and migration file together.

## Useful Commands

```bash
alembic current
alembic history
alembic upgrade head
alembic downgrade -1
```

## Common Errors

### `DATABASE_URL environment variable is required`

- Set `DATABASE_URL` in shell or `.env`
- Run commands from project root

### `Target database is not up to date`

- Run `alembic upgrade head`
- Re-run autogenerate command

### Connection refused to Postgres

- Ensure local DB container is running
- Confirm `DATABASE_URL` host/port/user/password are correct

## Rules

- Do not make manual schema edits directly in DB.
- Every schema change must have a migration file.
- Every migration must include `upgrade()` and `downgrade()`.
