---
name: deploy-service
description: Deploy to Cloud Run using gcloud
triggers: [deploy, cloud run, gcloud]
---

# Deploy Service

Deploys the application to Google Cloud Run.

## Deploy
```bash
gcloud run deploy my-app --image gcr.io/my-project/my-app --region us-central1
```
