# Database Migration Guide

The project now uses Alembic for explicit database schema management. The API process no longer calls SQLAlchemy `Base.metadata.create_all()` at import/startup.

## First setup

Install dependencies and configure `DATABASE_URL` if using a database other than the default SQLite file:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## Existing local databases

The initial revision (`0001_baseline`) is deliberately compatible with databases previously created by the application's startup `create_all()`: it creates any missing tables using SQLAlchemy metadata with `checkfirst=True`, then Alembic records the baseline revision. It does not drop existing data.

Before running it against a valuable database, take a tested backup. Set `DATABASE_URL` to the exact same database URL used by the application, then run:

```bash
alembic current
alembic upgrade head
alembic current
```

## Future schema changes

Create a reviewed revision after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe schema change"
```

Inspect the generated file before applying it. Autogenerate is a draft, not a substitute for review. Apply with `alembic upgrade head`.

## Important limitations

- The baseline creates missing tables, but it does not repair missing or mismatched columns in pre-existing tables. Compare existing production schemas before adoption; create a dedicated repair migration if drift is found.
- The baseline downgrade is intentionally non-destructive. It does not delete application tables or user data.
- CI runs `alembic upgrade head` before backend tests to verify a clean database can be initialized.
- Production deployments must run migrations as a controlled release step, not concurrently from every API worker.
