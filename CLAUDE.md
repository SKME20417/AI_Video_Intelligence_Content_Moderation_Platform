# AI Video Intelligence & Content Moderation Platform — Claude Rules

## Project Identity
This is an enterprise-grade AI platform for analyzing live and recorded video content for safety, compliance, and intelligence. It serves YouTube-like platforms, edtech, social media, and surveillance use cases. Content moderation accuracy and safety are the highest-priority concerns — never sacrifice safety for speed or convenience.

## Tech Stack (Non-Negotiable)
| Layer | Technology |
|---|---|
| Backend API | Python 3.11 + FastAPI (async) |
| Frontend | Next.js 14 (App Router) + TypeScript + Tailwind CSS |
| Video Processing | FFmpeg + OpenCV + PyAV |
| ML Framework | PyTorch 2.x + CUDA 12.x |
| Object Detection | YOLOv8 (Ultralytics) |
| Face Detection | RetinaFace / InsightFace |
| Scene Classification | CLIP (ViT-L/14) |
| Action Recognition | SlowFast / VideoMAE |
| ASR | OpenAI Whisper large-v3 |
| Toxicity/NLP | RoBERTa fine-tuned + Perspective API |
| OCR | PaddleOCR |
| Inference Server | NVIDIA Triton Inference Server |
| Message Queue | Apache Kafka + Confluent Schema Registry |
| Task Queue | Celery + Redis 7 |
| Primary Database | PostgreSQL 16 + pgvector |
| Cache | Redis 7 |
| Object Storage | AWS S3 / MinIO (local dev) |
| Container | Docker + Kubernetes |
| Auth | Keycloak (OAuth2/OIDC) + JWT RS256 |
| Monitoring | Prometheus + Grafana + OpenTelemetry/Jaeger |
| CDN | CloudFront / Fastly |
| Experiment Tracking | MLflow |
| CI/CD | GitHub Actions + ArgoCD |

## Service Architecture
```
┌─────────────────────────────────────────────┐
│         Frontend (Next.js 14)               │
│  Video Dashboard | Moderation Queue         │
│  Live Monitor | Analytics | Admin Panel     │
└──────────────────┬──────────────────────────┘
                   │ REST / WebSocket
┌──────────────────▼──────────────────────────┐
│          API Gateway (FastAPI)              │
│  Auth/RBAC | Rate Limiting | Routing        │
└──┬──────────────┬───────────────┬───────────┘
   │              │               │
┌──▼──────┐ ┌────▼──────┐ ┌──────▼──────┐
│ Video   │ │Moderation │ │ Analytics   │
│Ingestion│ │ Service   │ │  Service    │
│ Service │ │           │ │             │
└──┬──────┘ └────┬──────┘ └─────────────┘
   │              │
┌──▼──────────────▼──────────────────────────┐
│              Apache Kafka                  │
│  video.ingested | frames.extracted         │
│  audio.extracted | inference.results.*     │
│  moderation.decisions | alerts.flagged     │
└──┬─────────────────────────────────────────┘
   │
┌──▼──────────────────────────────────────────┐
│           Celery Worker Pools               │
│  frame_extraction | vision_inference        │
│  audio_inference  | moderation              │
└──┬──────────────────────────────────────────┘
   │
┌──▼──────────────────────────────────────────┐
│     NVIDIA Triton Inference Server          │
│  YOLOv8 | CLIP | RetinaFace | SlowFast     │
│  Whisper | RoBERTa | PaddleOCR             │
└──┬──────────────────────────────────────────┘
   │
┌──▼──────────────────────────────────────────┐
│            Data Layer                       │
│  PostgreSQL+pgvector | Redis | S3/MinIO    │
└─────────────────────────────────────────────┘
```

## Project Structure (Target)
```
/
├── backend/
│   ├── api/                    # FastAPI app, routers, middleware
│   ├── services/               # Business logic services
│   ├── workers/                # Celery task definitions
│   ├── ml/                     # ML pipeline modules (CV, NLP, moderation)
│   ├── models/                 # SQLAlchemy ORM models
│   ├── repositories/           # DB access layer
│   ├── schemas/                # Pydantic DTOs
│   └── core/                   # Config, logging, security utilities
├── frontend/
│   ├── app/                    # Next.js App Router pages
│   ├── components/             # UI components
│   ├── lib/                    # API clients, hooks, utilities
│   └── store/                  # Zustand state stores
├── infra/
│   ├── k8s/                    # Kubernetes manifests
│   ├── docker/                 # Dockerfiles per service
│   └── terraform/              # Cloud infrastructure as code
├── models/
│   └── triton/                 # Triton model repository configs
├── docs/
│   ├── architecture.md
│   ├── metrics.md
│   └── model_benchmarks.md
├── cloud.md                    # Architecture reference (this project)
└── CLAUDE.md                   # This file
```

## Core Engineering Principles

### Safety First
- Content moderation decisions affect real people. False negatives (missing harmful content) are more dangerous than false positives (wrongly flagging safe content) — calibrate accordingly.
- CSAM detection is mandatory, non-configurable, and cannot be disabled by any tenant or admin.
- Never auto-delete evidence of serious violations — quarantine and escalate.
- Human review is required for borderline cases — AI makes recommendations, humans make final calls.

### Async Everything
- This platform processes video at scale — blocking I/O is never acceptable in API handlers.
- Use `asyncio.run_in_executor()` for all blocking operations (FFmpeg, OpenCV, file I/O).
- Dispatch all compute-heavy work to Celery workers immediately.

### Model Results Are Not Truth
- Inference output is a probability score, not a ground truth verdict.
- Always apply policy thresholds before taking action on model output.
- Log model version alongside every prediction — required for audit and debugging.

### Security & Privacy By Design
- Detected faces are pseudonymized unless reviewer access is explicitly granted.
- No PII in logs, no credentials in code, no raw video bytes in databases.
- Tenant data isolation enforced at every layer (DB RLS, S3 prefixes, API key scoping).

## Rule Files (Applied by Context)
| File | Applied When |
|---|---|
| `backend-python.md` | Editing Python API or service code |
| `frontend-nextjs.md` | Editing Next.js/TypeScript files |
| `realtime-infrastructure.md` | Editing Kafka, WebSocket, or Celery code |
| `video-processing.md` | Editing FFmpeg/OpenCV/ingestion pipelines |
| `computer-vision.md` | Editing CV model inference or detection code |
| `ml-inference.md` | Editing Triton serving or GPU inference code |
| `nlp-pipeline.md` | Editing ASR, toxicity, or NLP classifiers |
| `content-moderation.md` | Editing moderation engine or policy logic |
| `analytics.md` | Editing dashboards, metrics, or reporting |
| `security.md` | Editing auth, data access, or sensitive logic |
| `admin-panel.md` | Editing admin UI or configuration features |
| `agent-copilot.md` | Editing live stream processing |
| `automation.md` | Editing ML training or retraining pipelines |
| `customer-context.md` | Editing data storage or retention logic |
| `integrations.md` | Editing third-party API integrations |
| `multi-language.md` | Editing multilingual content handling |
| `omni-channel.md` | Editing multi-tenant or platform management |
| `rag.md` | Editing duplicate/similarity detection |
| `ticketing.md` | Editing escalation or incident management |
| `voice-video.md` | Editing video delivery, CDN, or HLS |
