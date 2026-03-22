# AI Video Intelligence & Content Moderation Platform
## Cloud Architecture Reference

**Version:** 1.0.0
**Date:** 2026-03-22
**Architect:** Super Architect Mode

---

## 1. Platform Overview

An enterprise-grade, GPU-accelerated platform that ingests live and recorded video, performs multi-modal AI analysis (computer vision + audio NLP), and produces real-time moderation decisions with a full human review workflow.

### Core Capabilities
- Real-time live stream moderation (RTMP/HLS input)
- Uploaded video batch moderation (MP4, MOV, AVI, MKV, WebM)
- Computer vision: object detection, face detection, scene classification, NSFW detection, violence detection, OCR
- Audio NLP: speech-to-text (ASR), toxicity detection, hate speech detection, multi-language support
- Duplicate & similarity detection (perceptual hash + semantic embeddings)
- Human review queue with SLA enforcement
- Configurable auto-moderation engine with policy versioning
- Multi-tenant, white-label capable
- Analytics, reporting, and model performance monitoring

---

## 2. Technology Stack

### Backend Services
| Component | Technology | Justification |
|---|---|---|
| API Framework | FastAPI (Python 3.11) | Async-native, type-safe, OpenAPI auto-docs, perfect for ML/video workloads |
| Task Queue | Celery + Redis 7 | Mature, GPU-worker-aware, flexible queue routing |
| Message Bus | Apache Kafka | High-throughput event streaming for video pipelines |
| Schema Registry | Confluent Schema Registry | Enforce Avro schemas on Kafka topics |
| DB ORM | SQLAlchemy 2.x (async) | Async-native, type-safe, supports PostgreSQL advanced features |

### Frontend
| Component | Technology | Justification |
|---|---|---|
| Framework | Next.js 14 (App Router) | SSR + streaming, best-in-class React ecosystem |
| Language | TypeScript (strict) | Type safety for complex video + moderation UI |
| Styling | Tailwind CSS | Fast, consistent, design-system-friendly |
| State | Zustand | Lightweight global state for moderation queue + alerts |
| Charts | Recharts / Tremor | Production-ready time-series and analytics charts |
| Video Player | HLS.js | Adaptive bitrate HLS playback with programmatic control |

### ML / AI Stack
| Model | Technology | Task |
|---|---|---|
| Object Detection | YOLOv8 (Ultralytics) → TensorRT | Violence, weapons, dangerous objects |
| Face Detection | RetinaFace / InsightFace → ONNX | Face bounding boxes + embeddings |
| Scene Classification | CLIP ViT-L/14 → TensorRT | Zero-shot + fine-tuned content categories |
| NSFW Detection | Custom fine-tuned CNN → TensorRT | Explicit / suggestive content |
| Action Recognition | SlowFast / VideoMAE | Violence/fighting on frame sequences |
| OCR | PaddleOCR | Detect hateful/offensive text in video |
| ASR | OpenAI Whisper large-v3 | Speech-to-text, 90+ languages |
| Speaker Diarization | pyannote.audio | Who speaks when |
| Toxicity (fast) | Perspective API (Google) | First-pass pre-filter |
| Hate Speech (deep) | RoBERTa fine-tuned | Per-category scores |
| Multilingual NLP | XLM-RoBERTa | Unsupported language fallback |
| Inference Server | NVIDIA Triton Inference Server | Unified GPU inference, batching, TRT optimization |

### Data Layer
| Store | Technology | Purpose |
|---|---|---|
| Primary DB | PostgreSQL 16 | Metadata, decisions, users, policies, audit logs |
| Vector Search | pgvector extension | Face embeddings, CLIP fingerprints, similarity search |
| Cache | Redis 7 | Hot configs, session state, Celery broker |
| Object Storage | AWS S3 / MinIO | Videos, frames, audio, HLS segments, model artifacts |
| Experiment Tracking | MLflow | Model registry, training runs, artifact versioning |

### Infrastructure
| Component | Technology |
|---|---|
| Containers | Docker |
| Orchestration | Kubernetes (EKS/GKE/self-hosted) |
| GPU Nodes | NVIDIA A10G or A100 (inference), V100/A100 (training) |
| CDN | AWS CloudFront / Fastly |
| Auth | Keycloak (OAuth2/OIDC) |
| Secrets | AWS Secrets Manager / HashiCorp Vault |
| Monitoring | Prometheus + Grafana |
| Tracing | OpenTelemetry → Jaeger / AWS X-Ray |
| Error Tracking | Sentry |
| CI/CD | GitHub Actions + ArgoCD |
| IaC | Terraform |

---

## 3. System Architecture

```
                    ┌───────────────────────────────────────────┐
                    │         CLIENTS / CONTENT SOURCES         │
                    │  Web Upload | RTMP Stream | API Client    │
                    │  S3 Event Trigger | Platform Webhook      │
                    └──────────────────┬────────────────────────┘
                                       │ HTTPS / RTMP
                    ┌──────────────────▼────────────────────────┐
                    │           API GATEWAY LAYER               │
                    │  (FastAPI) Auth | Rate Limit | Routing    │
                    │  TLS Termination | Request Validation     │
                    └──┬─────────────┬──────────────┬───────────┘
                       │             │              │
          ┌────────────▼──┐  ┌───────▼──────┐  ┌──▼──────────────┐
          │ Video Ingestion│  │  Moderation  │  │   Analytics     │
          │    Service    │  │   Service    │  │    Service      │
          │               │  │              │  │                 │
          │ • Validate    │  │ • Policy Eng │  │ • Metrics Agg   │
          │ • Store S3    │  │ • Human Queue│  │ • Model Monitor │
          │ • Assign UUID │  │ • Alert Mgmt │  │ • Reports       │
          └──────┬─────────┘  └───────┬──────┘  └─────────────────┘
                 │                    │
          ┌──────▼────────────────────▼──────────────────────────┐
          │                  APACHE KAFKA                        │
          │                                                      │
          │  video.ingested          → Frame Extraction Worker  │
          │  video.frames.extracted  → Vision Inference Worker  │
          │  audio.segments.extracted→ Audio NLP Worker         │
          │  inference.results.vision→ Moderation Engine Worker │
          │  inference.results.audio → Moderation Engine Worker │
          │  moderation.decisions    → Analytics + Webhooks     │
          │  alerts.flagged          → Alert Dispatcher         │
          │  *.dlq                   → Dead Letter Queues       │
          └──────────────────────────────────────────────────────┘
                 │
          ┌──────▼──────────────────────────────────────────────┐
          │              CELERY WORKER POOLS                    │
          │                                                     │
          │  queue.frame_extraction  (CPU workers, FFmpeg/CV)  │
          │  queue.vision_inference  (GPU workers, CV models)  │
          │  queue.audio_inference   (GPU workers, Whisper+NLP)│
          │  queue.moderation        (CPU workers, rule engine)│
          │  queue.reports           (CPU workers, analytics)  │
          └──────┬──────────────────────────────────────────────┘
                 │ gRPC
          ┌──────▼──────────────────────────────────────────────┐
          │        NVIDIA TRITON INFERENCE SERVER               │
          │                                                     │
          │  /models/yolov8/         Object Detection          │
          │  /models/retinaface/     Face Detection            │
          │  /models/clip/           Scene + Similarity        │
          │  /models/nsfw_detector/  Explicit Content          │
          │  /models/slowfast/       Action Recognition        │
          │  /models/whisper/        Speech-to-Text            │
          │  /models/roberta_hate/   Hate Speech               │
          │  /models/paddleocr/      Text in Video             │
          └──────────────────────────────────────────────────────┘
                 │
          ┌──────▼──────────────────────────────────────────────┐
          │                  DATA LAYER                         │
          │                                                     │
          │  PostgreSQL 16 + pgvector   Redis 7                │
          │  S3 / MinIO                 MLflow                  │
          └──────────────────────────────────────────────────────┘
```

---

## 4. Data Flow — Video Moderation

### Uploaded Video Flow
```
1. Client uploads video → API Gateway validates (MIME, size, malware scan)
2. VideoIngestionService: store raw video to S3, create DB record, emit video.ingested
3. FrameExtractionWorker (Celery):
   - FFmpeg: extract frames @ 1fps + scene changes → S3, emit video.frames.extracted
   - FFmpeg: extract audio as WAV 16kHz → S3, emit audio.segments.extracted
4. VisionInferenceWorker (Celery + Triton):
   - Batch frames → YOLOv8 (objects/violence/weapons)
   - Batch frames → RetinaFace (faces + embeddings)
   - Batch frames → CLIP (scene classification)
   - Batch frames → NSFW detector
   - Emit inference.results.vision
5. AudioNLPWorker (Celery + Triton):
   - Whisper → transcript with timestamps
   - Language detection → route to appropriate classifier
   - Perspective API → toxicity pre-filter
   - RoBERTa → hate speech scores per segment
   - Emit inference.results.audio
6. FingerprintWorker (Celery):
   - Compute pHash from keyframes
   - Compute CLIP embedding fingerprint
   - Query pgvector for similar/duplicate content
7. ModerationEngine (Celery):
   - Aggregate all inference results
   - Apply policy thresholds (auto_approve / auto_reject / human_review)
   - Write ModerationDecision to DB
   - Emit moderation.decisions
8. If human_review: push to ReviewQueue, notify available reviewer
9. If auto_reject / CRITICAL: emit alerts.flagged, trigger alert dispatcher
10. WebSocket push: update frontend dashboard with decision
```

### Live Stream Flow
```
1. RTMP stream authenticated at gateway → assign stream_session_id
2. Stream segmented into 2-second chunks → S3 + Kafka
3. Parallel: frames sampled @ 2fps → vision inference (same as above)
4. Parallel: audio extracted → ASR + NLP (same as above)
5. Decision target: < 10 seconds per segment
6. Auto-reject → immediate stream suspension + alert
7. High-risk detection → increase sampling to 4fps
```

---

## 5. Kubernetes Deployment Architecture

```
Namespace: video-platform
├── Deployment: api-gateway          (2–10 replicas, HPA by req/s)
├── Deployment: video-ingestion      (2–5 replicas)
├── Deployment: moderation-service   (2–5 replicas)
├── Deployment: analytics-service    (2–3 replicas)
├── Deployment: celery-frame-workers (4–20 replicas, CPU nodes)
├── Deployment: celery-vision-workers(2–8 replicas, GPU nodes A10G)
├── Deployment: celery-audio-workers (2–6 replicas, GPU nodes A10G)
├── Deployment: celery-mod-workers   (4–10 replicas, CPU nodes)
├── StatefulSet: triton-server       (1–4 replicas, A100 GPU nodes)
├── StatefulSet: kafka-cluster       (3 brokers)
├── StatefulSet: postgresql          (RDS or managed)
├── StatefulSet: redis               (ElastiCache or managed)
└── Deployment: frontend             (2–5 replicas, CDN-fronted)
```

---

## 6. Security Architecture

- **Network**: All services in private VPC. Only API Gateway and Frontend exposed via ALB.
- **Auth**: Keycloak issues RS256 JWTs. Every service validates JWT on every request.
- **RBAC**: `super_admin` | `admin` | `reviewer` | `analyst` | `api_client`
- **Secrets**: All credentials in AWS Secrets Manager — injected as K8s secrets via External Secrets Operator.
- **Encryption**: AES-256 at rest (S3 SSE-KMS, RDS encryption). TLS 1.3 in transit.
- **Content**: Uploaded files scanned by ClamAV before processing. MIME + magic byte validation.
- **CSAM**: PhotoDNA/NCMEC hash matching mandatory. Evidence quarantine, never delete.
- **Audit**: Immutable audit log for all moderation decisions, policy changes, privileged actions.

---

## 7. Credentials & Configuration Required

### AWS
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (or IAM role)
- S3 bucket names (raw video, HLS, frames, audio, models, training data)
- CloudFront distribution ID + key pair (for signed URLs)
- SES verified sender domain (for email alerts)

### ML Services
- `PERSPECTIVE_API_KEY` (Google Cloud — for toxicity pre-filtering)
- `NCMEC_API_KEY` (for CSAM hash reporting, production only)

### Infrastructure
- PostgreSQL connection string
- Redis connection string
- Kafka bootstrap servers + Schema Registry URL
- Keycloak realm URL + client credentials

### Notifications
- SendGrid API key (email alerts)
- Slack webhook URL (ops alerts)
- PagerDuty/Opsgenie API key (critical alerts)

### Monitoring
- Sentry DSN (error tracking)
- Grafana admin credentials

---

## 8. Performance Targets

| Operation | Target |
|---|---|
| Upload to first frames in Kafka | < 5 seconds |
| End-to-end moderation (uploaded, <5min video) | < 30 seconds |
| Live stream segment moderation | < 10 seconds |
| Vision inference (per 32-frame batch, A10G) | < 2 seconds |
| Audio inference (30s audio segment, A10G) | < 3 seconds |
| WebSocket alert delivery | < 500ms |
| Dashboard API response | < 200ms |
| Moderation queue load | < 300ms |
| CDN first segment TTFB | < 200ms |
| pgvector ANN similarity search | < 50ms |

---

## 9. Development Setup (Local)

```bash
# Prerequisites: Docker Desktop, NVIDIA Container Toolkit (for GPU), Python 3.11, Node.js 20

# 1. Start infrastructure (Kafka, PostgreSQL, Redis, MinIO, Triton)
docker compose -f infra/docker/docker-compose.dev.yml up -d

# 2. Backend setup
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn api.main:app --reload --port 8000

# 3. Celery workers (separate terminals)
celery -A workers.app worker -Q frame_extraction -c 4
celery -A workers.app worker -Q vision_inference -c 1  # needs GPU
celery -A workers.app worker -Q audio_inference -c 1   # needs GPU
celery -A workers.app worker -Q moderation -c 4

# 4. Frontend
cd frontend
npm install
npm run dev  # http://localhost:3000
```

### Without GPU (CPU Fallback for Dev)
Set `TRITON_ENABLED=false` in `.env` — workers fall back to direct PyTorch inference (slower, for dev only).

---

## 10. Monitoring Dashboards (Grafana)

| Dashboard | Key Panels |
|---|---|
| Platform Overview | Videos/hour, decisions/hour, queue depth, error rate |
| GPU Cluster | GPU utilization, memory, inference latency P95, throughput |
| Kafka Cluster | Consumer lag per topic/group, produce/consume rates |
| Moderation Funnel | Auto-approve %, auto-reject %, human review %, SLA compliance |
| Model Performance | Per-model accuracy, confidence distributions, drift score |
| API Health | Request rate, error rate, latency P50/P95/P99 per endpoint |
| Celery Workers | Queue depth per queue, task success/failure/retry rates |
