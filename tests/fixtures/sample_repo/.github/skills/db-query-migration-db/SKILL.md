---
name: db-query-migration-db
description: Query postgresql database (migration-db)
triggers: [database, query, sql, postgresql]
inputs:
  - name: query
    description: SQL query to execute
---

# Database Query — postgresql (migration-db)

Runs queries against the postgresql database via `$DATABASE_URL`.

## Check Tables
Available tables: `users, orders`

## Row Count
```bash
psql $DATABASE_URL -c 'SELECT COUNT(*) FROM users'
```
