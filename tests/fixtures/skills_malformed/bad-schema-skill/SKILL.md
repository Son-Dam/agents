---
name: bad-schema-query
description: Query nonexistent table
---

# Bad Schema Query

```bash
psql $DATABASE_URL -c 'SELECT * FROM nonexistent_table_xyz WHERE id = 1'
```
