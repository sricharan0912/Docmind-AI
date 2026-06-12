# DocMind AI

> Production-grade RAG-powered Document Q&A with multi-agent LangGraph orchestration.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2-orange)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![GCP](https://img.shields.io/badge/GCP-Cloud%20Run-blue)

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│              Next.js 14 Frontend (Cloud Run)          │
│  Chat UI (SSE) │ Document Library │ Session Sidebar   │
└──────────────────────┬───────────────────────────────┘
                       │ REST + SSE
┌──────────────────────▼───────────────────────────────┐
│              FastAPI Backend (Cloud Run)               │
│  /v1/documents  /v1/chat  /v1/sessions  /v1/health   │
│  API Key Auth │ Rate Limiting │ JSON Logging          │
└──┬────────────┬──────────────────────────────────────┘
   │            │
   ▼            ▼
[GCS]     [Cloud Tasks] ──────────────────────────────┐
[Firestore]  (async queue)                             ▼
                                         [Ingestion Pipeline]
                                          PDF/DOCX/TXT/HTML
                                          → Chunk → Embed
                                          → Pinecone upsert

[Chat Request]
   │
   ▼
[Semantic Cache]  ──hit──→ stream cached response
   │ miss
   ▼
[LangGraph StateGraph]
   │
   ├─ Router Node (gpt-4o-mini) → rag | summarize | web_search | clarify
   │
   ├─ Retrieval Node → Pinecone dense + BM25 sparse + RRF + Voyage rerank
   │       └── score < 0.35 → Web Search Node (Tavily)
   │
   ├─ Summarizer Node (gpt-4o-mini)
   │
   ├─ Citation Node → source excerpts with page numbers
   │
   └─ Answer Node (gpt-4o) → SSE streaming

   LangSmith traces every node invocation.
   Redis semantic cache (cosine ≥ 0.92, 24h TTL) short-circuits repeated queries.
```

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | GPT-4o (answers) + GPT-4o-mini (routing/summarization) |
| Embeddings | Voyage AI `voyage-3` (1024-dim) |
| Reranking | Voyage AI `rerank-2` |
| Vector DB | Pinecone (namespaced per-document + global) |
| Orchestration | LangGraph `StateGraph` with 6 nodes |
| Retrieval | Hybrid: Pinecone dense + BM25 sparse + Reciprocal Rank Fusion |
| Cache | Redis semantic cache (cosine similarity) |
| Web Search | Tavily AI |
| Observability | LangSmith distributed tracing |
| Backend | FastAPI + uvicorn (async) |
| Frontend | Next.js 14 App Router + shadcn/ui + Tailwind |
| Storage | GCP Cloud Storage |
| Metadata/Sessions | GCP Firestore |
| Background Jobs | GCP Cloud Tasks |
| Deployment | GCP Cloud Run (serverless containers) |
| CI/CD | GCP Cloud Build |

## Quick Start

### Prerequisites

- Python 3.12+ and [Poetry](https://python-poetry.org/)
- Node.js 20+
- Docker + Docker Compose
- API keys: OpenAI, Voyage AI, Pinecone, Tavily, LangSmith

### 1. Configure environment

```bash
cp .env.example .env
# Fill in all API keys in .env
```

### 2. Run locally with Docker Compose

```bash
make dev
# Backend:  http://localhost:8000
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

### 3. Run backend tests

```bash
make test
```

### 4. Run RAGAS evaluation

```bash
make eval
```

## API Reference

Full OpenAPI docs at `/docs` when running in development mode.

### Core Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/v1/documents/upload` | Upload a document (async ingestion) |
| `GET` | `/v1/documents` | List all documents with status |
| `DELETE` | `/v1/documents/{id}` | Delete document + embeddings |
| `GET` | `/v1/chat` | SSE streaming Q&A |
| `GET` | `/v1/sessions/{id}/history` | Conversation history |
| `DELETE` | `/v1/sessions/{id}` | Clear session |
| `GET` | `/v1/health` | Health + dependency status |

### Authentication

All endpoints (except `/health`) require `X-API-Key: <your-key>` header.

### SSE Event Stream

```
event: token      data: {"token": "...", "index": N}
event: citation   data: {"citations": [...]}
event: metadata   data: {"route_taken": "rag", "latency_ms": 1234, ...}
event: done       data: {}
```

## Project Structure

```
docmind/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph nodes + StateGraph
│   │   ├── api/             # FastAPI routers
│   │   ├── core/            # Logging, exceptions
│   │   ├── models/          # Pydantic schemas
│   │   ├── rag/
│   │   │   ├── ingestion/   # Parsers, chunker, embedder
│   │   │   ├── retrieval/   # Pinecone, BM25, RRF, reranker
│   │   │   └── cache/       # Semantic cache
│   │   ├── services/        # GCS, Cloud Tasks, metrics
│   │   └── db/              # Firestore repositories
│   ├── tasks/               # Cloud Tasks handlers
│   └── tests/               # Unit, integration, RAGAS eval
├── frontend/
│   └── src/
│       ├── app/             # Next.js pages (App Router)
│       ├── components/      # Chat, document, layout components
│       ├── hooks/           # useChat, useDocuments
│       └── lib/             # API client, SSE client, store
└── infra/
    ├── cloudbuild.yaml      # CI/CD pipeline
    ├── cloudrun/            # Cloud Run service definitions
    └── cloudtasks/          # Queue configuration
```

## Deployment

```bash
# Deploy to GCP Cloud Run
gcloud run deploy docmind-backend \
  --image us-central1-docker.pkg.dev/PROJECT_ID/docmind/backend:latest \
  --region us-central1 \
  --platform managed

gcloud run deploy docmind-frontend \
  --image us-central1-docker.pkg.dev/PROJECT_ID/docmind/frontend:latest \
  --region us-central1 \
  --platform managed
```

## Key Engineering Decisions

- **Voyage AI over OpenAI embeddings** — `voyage-3` outperforms `text-embedding-3-large` on BEIR benchmarks, providing better retrieval quality.
- **Namespaced Pinecone** — each document gets its own namespace enabling O(1) single-doc scoping without post-filter overhead.
- **RRF over score normalization** — Reciprocal Rank Fusion is rank-based and avoids the calibration problems of normalizing scores across different retrieval systems.
- **GPT-4o-mini for routing + summarization** — significantly cheaper and faster than GPT-4o; correctness requirements for routing are lower than for final answer generation.
- **Cloud Tasks over Celery** — eliminates the Redis/RabbitMQ broker dependency for async jobs; native GCP IAM integration; pay-per-use pricing.
- **SSE over WebSocket** — simpler server implementation (standard HTTP), works through all proxies and load balancers including Cloud Run.

---

Built with GPT-4o + LangGraph + Pinecone + GCP.
