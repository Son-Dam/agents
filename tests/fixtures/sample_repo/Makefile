.PHONY: test lint deploy migrate

test:
	pytest tests/ --cov=src --cov-report=term-missing

lint:
	ruff check src/ && mypy src/

deploy:
	gcloud run deploy my-app --image gcr.io/my-project-123/my-app --region us-central1

migrate:
	alembic upgrade head
