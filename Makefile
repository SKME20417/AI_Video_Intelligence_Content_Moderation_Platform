.PHONY: dev-up dev-down backend frontend workers migrate help

## Start all dev infrastructure (Kafka, Postgres, Redis, MinIO, etc.)
dev-up:
	docker compose -f infra/docker/docker-compose.dev.yml up -d
	@echo "Dev stack running. Services:"
	@echo "  PostgreSQL : localhost:5432"
	@echo "  Redis      : localhost:6379"
	@echo "  Kafka      : localhost:9092"
	@echo "  MinIO      : http://localhost:9000  (console: http://localhost:9001)"
	@echo "  Kafka UI   : http://localhost:8082"
	@echo "  Prometheus : http://localhost:9090"
	@echo "  Grafana    : http://localhost:3001  (admin/vip_grafana_password)"
	@echo "  Flower     : http://localhost:5555  (admin/vip_flower_password)"

## Stop all dev infrastructure
dev-down:
	docker compose -f infra/docker/docker-compose.dev.yml down

## Run backend API
backend:
	cd backend && uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000

## Run frontend
frontend:
	cd frontend && npm run dev

## Run Celery workers (frame extraction)
worker-frame:
	cd backend && celery -A backend.workers.app worker -Q frame_extraction -c 4 --loglevel=info

## Run Celery workers (moderation)
worker-mod:
	cd backend && celery -A backend.workers.app worker -Q moderation,vision_inference,audio_inference -c 2 --loglevel=info

## Run database migrations
migrate:
	cd backend && alembic -c db/alembic.ini upgrade head

## Generate new Alembic migration
migration:
	cd backend && alembic -c db/alembic.ini revision --autogenerate -m "$(MSG)"

## Install backend dependencies
install-backend:
	cd backend && pip install -r requirements.txt

## Install frontend dependencies
install-frontend:
	cd frontend && npm install

## Run backend tests
test-backend:
	cd backend && python -m pytest -v

## Run frontend lint
lint-frontend:
	cd frontend && npm run lint

help:
	@echo "VIP Platform — Development Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'
