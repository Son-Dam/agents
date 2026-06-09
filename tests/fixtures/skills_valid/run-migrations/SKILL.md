---
name: run-migrations
description: Run database migrations with Alembic
triggers: [migrate, alembic, database]
---

# Run Migrations

Applies pending database migrations.

## Upgrade to Latest
```bash
alembic upgrade head
```

## Check Status
```bash
alembic current
```
