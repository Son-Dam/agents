---
name: cloud-logs-gcp-cloud-logging
description: Read logs from Google Cloud Logging (project: my-project-123)
triggers: [logs, cloud logging, gcloud, errors]
---

# Cloud Logging — gcp-cloud-logging

Reads logs from Google Cloud Logging for project `my-project-123`.

## Recent Errors
```bash
gcloud logging read 'severity>=ERROR' --project=my-project-123 --limit=50
```

## Tail Logs (last 1 hour)
```bash
gcloud logging read 'severity>=INFO' --project=my-project-123 --freshness=1h --limit=100
```
