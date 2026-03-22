# AI Video Intelligence & Content Moderation Platform

Enterprise-grade AI platform for analyzing live and recorded video content for safety, compliance, and intelligence.

## Quick Start

### 1. Copy environment config
```bash
cp .env.example .env
# Edit .env — all placeholder values work for local dev
```

### 2. Start infrastructure
```bash
make dev-up
```

### 3. Install dependencies
```bash
make install-backend
make install-frontend
```

### 4. Run migrations
```bash
make migrate
```

### 5. Start services
```bash
# Terminal 1 — API
make backend

# Terminal 2 — Frontend
make frontend

# Terminal 3 — Workers
make worker-frame

# Terminal 4 — Moderation workers
make worker-mod
```

Open **http://localhost:3000** to access the dashboard.

## Architecture

See [cloud.md](./cloud.md) for full system architecture documentation.

## Services

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/api/docs |
| MinIO Console | http://localhost:9001 |
| Kafka UI | http://localhost:8082 |
| Grafana | http://localhost:3001 |
| Flower (Celery) | http://localhost:5555 |
| Prometheus | http://localhost:9090 |

## Tech Stack

- **Backend**: Python 3.11 + FastAPI + Celery
- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS
- **ML**: PyTorch + Triton Inference Server (NVIDIA)
- **CV Models**: YOLOv8, CLIP, RetinaFace, SlowFast
- **Audio NLP**: Whisper, RoBERTa, Perspective API
- **Streaming**: Apache Kafka
- **Storage**: PostgreSQL + pgvector + Redis + S3/MinIO
