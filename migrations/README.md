# Create A Migration (Developer Steps)

Use this when you make schema changes in the ORM models.

## Where To Run Commands

Run all commands from this exact folder:

```powershell
`312826_Integration-Hub (root directory)
```

This folder must contain `alembic.ini`.

## Before Running Commands

1. Update your ORM model(s) in:
	- `src/reinvention_ai_integration_hub/tenantconfig/database.py`
2. Make sure your local DB is up and reachable.
3. Make sure `DATABASE_URL` points to your local/dev database.

## Required Commands

1. Create migration file from model changes:

```bash
alembic revision --autogenerate -m "short description"
```

## Review the generated migration in `migrations/versions/`:
	- Check `upgrade()` contains the expected schema change.
	- Check `downgrade()` correctly reverses it.

2. Apply migration to local DB:

```bash
alembic upgrade head
```

3. Check current migration version:

```bash
alembic current
```
