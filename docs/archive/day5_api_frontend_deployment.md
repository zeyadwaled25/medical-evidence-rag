# Day 5 Milestone Report: API, Frontend, and Deployment Integration

**Project**: Medical Evidence RAG  
**Domain**: Adult Primary Hypertension Clinical Guidelines (NICE NG136 & WHO 2021)  
**Milestone**: Day 5 Complete  
**Date**: 2026-08-20  
**Data Contracts**: Frozen `v1.0`

---

## 1. Executive Summary

Day 5 delivers a complete, production-oriented clinical decision support application wrapping the frozen Day 2 (Hybrid Retrieval), Day 3 (Grounding & Alignment), and Day 4 (Safety Guardrails) core.

### Accomplishments
1. **High-Performance FastAPI Backend (`api/`)**:
   - Single application entrypoint with asynchronous lifespan management.
   - Heavy neural models ([BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) and [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3)) and chunk registry loaded **once** during startup as singletons; zero per-request model reloading.
   - Endpoints: `GET /health`, `GET /ready`, `POST /api/v1/query`, and `GET /api/v1/evidence/{chunk_id}`.
   - Standardized JSON error envelope (`{ "error": { "code", "message", "request_id" } }`) with sanitized internal exceptions.
   - Distributed correlation via `X-Request-ID` and `X-Response-Time-MS` headers.
2. **Modern Next.js 15 + TypeScript Frontend (`frontend/`)**:
   - Clean, accessible clinical user interface with rich dark/light styling and glassmorphism.
   - Full bilingual support for English and Arabic with automatic Right-to-Left (RTL) text rendering.
   - Visual safety state renderers for `ANSWERED`, `PARTIALLY_SUPPORTED`, `INSUFFICIENT_EVIDENCE`, `OUT_OF_SCOPE`, and `CONFLICTING_EVIDENCE`.
   - Calibrated confidence badges (`HIGH`, `MEDIUM`, `LOW`).
   - Interactive claim-to-evidence citation chips with full provenance exploration in the Evidence Panel.
   - Differentiation between direct guideline recommendations and contextual supporting text.
3. **Production Containerization & Deployment**:
   - `Dockerfile.backend`: Multi-stage Python 3.11-slim container with healthchecks.
   - `Dockerfile.frontend`: Multi-stage Node.js container compiling a minimal standalone Next.js production image.
   - `docker-compose.yml`: Automated multi-service orchestration with healthcheck dependencies.
4. **Comprehensive Test & Smoke Suites**:
   - `tests/test_api.py`: 9 integration tests verifying health, readiness, query workflows, OOS safe refusal, validation errors, and chunk lookups.
   - `scripts/smoke_api.py`: Live end-to-end benchmark test verifying `Q05_EN`, `Q06_AR`, `Q19_EN`, and `Q20_AR`.
   - Full regression suite passing: **74/74 tests passed (100%)**.

---

## 2. System Architecture

```mermaid
flowchart TD
    User["Clinical User / Practitioner"] <-->|HTTP / JSON (Dual EN/AR)| Frontend["Next.js + TypeScript Frontend<br/>(Port 3000)"]
    Frontend <-->|REST API| FastAPI["FastAPI Application<br/>(Port 8000)"]

    subgraph BackendLayer ["FastAPI Service Layer (api/)"]
        FastAPI --> Middleware["RequestID & CORS Middleware"]
        Middleware --> Routes["API Routes (api/routes.py)"]
        Routes --> Endpoints["/health | /ready | /api/v1/query | /api/v1/evidence/{id}"]
        Endpoints --> Deps["Service Singletons (api/dependencies.py)"]
    end

    subgraph FrozenCore ["Frozen RAG Core (src/)"]
        Deps --> G1["Guardrail 1: Input Risk Classifier (src/safety.py)"]
        G1 --> Ret["EvidenceRetriever (Dense + BM25 V2 + RRF + Cross-Encoder)"]
        Ret --> G2["Guardrail 2: Retrieval Confidence Assessor (src/safety.py)"]
        G2 --> Gen["OpenAIGroundedGenerator (src/generation.py)"]
        Gen --> Grounding["Structural Grounding Check (src/grounding.py)"]
        Grounding --> Alignment["Task Evidence Alignment (src/alignment.py)"]
        Alignment --> G3["Guardrail 3: Unsupported Claim Verifier (src/safety.py)"]
        G3 --> Citations["Backend Citation Resolver"]
        Citations --> Calib["Strict Confidence Calibration"]
        Calib --> Response["GroundedAnswer -> QueryResponse"]
    end
```

---

## 3. API Contract Summary

| Endpoint | Method | Purpose | Response Schema |
|---|---|---|---|
| `/health` | `GET` | Basic process liveness | `{"status": "ok"}` |
| `/ready` | `GET` | Readiness & artifact verification | `ReadinessResponse` (retriever, generator, artifacts status) |
| `/api/v1/query` | `POST` | Execute grounded clinical query | `QueryResponse` (status, answer, claims, citations, confidence, limitation, latency_ms) |
| `/api/v1/evidence/{chunk_id}` | `GET` | Retrieve official chunk metadata | `EvidenceChunkModel` (document, org, section, pages, rec_ids, text) |

---

## 4. Verification & Validation Summary

| Test Suite | Total Tests | Passed | Pass Rate |
|---|---:|---:|---:|
| **Core Retrieval & Ingestion** | 26 | 26 | **100%** |
| **Grounding & Alignment** | 17 | 17 | **100%** |
| **Safety Guardrails** | 22 | 22 | **100%** |
| **FastAPI Backend (`test_api.py`)** | 9 | 9 | **100%** |
| **Full Pytest Suite** | **74** | **74** | **100%** |
| **Next.js Production Build** | Standalone Bundle | Success | **100%** |
| **End-to-End Live Smoke Test** | 4 Core Queries | Passed | **100%** |

---

## 5. Day 5 Conclusion

Day 5 is **COMPLETE**. The medical evidence RAG system is fully exposed as an operational, containerized, grounded clinical AI application.
