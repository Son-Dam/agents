---
name: gcp-cloud-run-my-project-123
description: Manage GCP Cloud Run services (project: my-project-123)
triggers: [gcloud, cloud run, deploy, gcp]
---

# GCP Cloud Run — my-project-123

Lists and manages Cloud Run services for project `my-project-123`.

## List Services
```bash
gcloud run services list --project=my-project-123 --region=us-central1
```

## Deploy Service
```bash
gcloud run deploy SERVICE_NAME --image IMAGE_URL --project=my-project-123 --region=us-central1
```
