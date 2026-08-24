# Final Repository Audit — Medical Evidence RAG

**Audit Date:** 2026-08-24  
**Auditor:** Final Release Pass  
**Repository:** medical-evidence-rag  

---

## Classification Legend

| Classification | Meaning |
|---|---|
| ACTIVE_RUNTIME | Required at runtime for the system to function |
| BUILD | Required only during build/compilation |
| TEST | Test files — required for CI/validation |
| EVALUATION | Evaluation datasets and benchmark definitions |
| DOCUMENTATION | Project documentation |
| HISTORICAL | Historical experiment/optimization artifacts preserved for auditability |
| LOCAL_ONLY | Local development artifacts, excluded from submission |

---

## Root Directory

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `README.md` | DOCUMENTATION | Project overview, quickstart, architecture | ✅ Yes |
| `requirements.txt` | BUILD | Python dependency manifest | ✅ Yes |
| `.env.example` | DOCUMENTATION | Environment variable template | ✅ Yes |
| `.env` | LOCAL_ONLY | Live secrets — gitignored | ❌ No |
| `.gitignore` | BUILD | Repository exclusion rules | ✅ Yes |
| `conftest.py` | TEST | Pytest session-scoped fixtures | ✅ Yes |

---

## api/ — FastAPI REST Application Layer

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `api/__init__.py` | ACTIVE_RUNTIME | Package marker | ✅ Yes |
| `api/main.py` | ACTIVE_RUNTIME | Application factory, lifespan, middleware, error handlers | ✅ Yes |
| `api/routes.py` | ACTIVE_RUNTIME | Query, evidence, health, readiness endpoints | ✅ Yes |
| `api/schemas.py` | ACTIVE_RUNTIME | Pydantic request/response models | ✅ Yes |
| `api/errors.py` | ACTIVE_RUNTIME | Custom exceptions and error handler functions | ✅ Yes |
| `api/dependencies.py` | ACTIVE_RUNTIME | Singleton service initialization and DI | ✅ Yes |

---

## src/ — Frozen RAG Core Pipeline

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `src/config/__init__.py` | ACTIVE_RUNTIME | Package marker | ✅ Yes |
| `src/config/settings.py` | ACTIVE_RUNTIME | Centralized typed configuration, YAML loading | ✅ Yes |
| `src/evidence.py` | ACTIVE_RUNTIME | Day 4 frozen data contracts (EvidenceChunk, GroundedAnswer, Claim, Citation, etc.) | ✅ Yes |
| `src/generation.py` | ACTIVE_RUNTIME | Grounded LLM generation with safety guardrails | ✅ Yes |
| `src/grounding.py` | ACTIVE_RUNTIME | Day 3 structural grounding and claim validation | ✅ Yes |
| `src/alignment.py` | ACTIVE_RUNTIME | Task-evidence alignment evaluation | ✅ Yes |
| `src/safety.py` | ACTIVE_RUNTIME | Day 4 safety guardrails (input risk, retrieval confidence, claim support) | ✅ Yes |
| `src/embeddings.py` | ACTIVE_RUNTIME | BGE-M3 embedding generation utilities | ✅ Yes |
| `src/evaluation.py` | ACTIVE_RUNTIME | Retrieval evaluation metrics (P@K, MAP) | ✅ Yes |
| `src/utils.py` | ACTIVE_RUNTIME | Shared utility functions | ✅ Yes |

### src/ingestion/ — Document Ingestion Pipeline

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `src/ingestion/__init__.py` | ACTIVE_RUNTIME | Package marker with public imports | ✅ Yes |
| `src/ingestion/pipeline.py` | ACTIVE_RUNTIME | End-to-end ingestion orchestration | ✅ Yes |
| `src/ingestion/chunker.py` | ACTIVE_RUNTIME | Section-aware clinical document chunking | ✅ Yes |
| `src/ingestion/clean.py` | ACTIVE_RUNTIME | PDF text cleaning and normalization | ✅ Yes |
| `src/ingestion/section_detection.py` | ACTIVE_RUNTIME | NICE/WHO section boundary detection | ✅ Yes |
| `src/ingestion/models.py` | ACTIVE_RUNTIME | Ingestion data models | ✅ Yes |

### src/retrieval/ — Frozen Retrieval Pipeline

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `src/retrieval/__init__.py` | ACTIVE_RUNTIME | Package marker with public imports | ✅ Yes |
| `src/retrieval/retriever.py` | ACTIVE_RUNTIME | Dense BGE-M3 retriever | ✅ Yes |
| `src/retrieval/bm25.py` | ACTIVE_RUNTIME | BM25 V2 with Arabic normalization | ✅ Yes |
| `src/retrieval/hybrid_retriever.py` | ACTIVE_RUNTIME | Dense + BM25 hybrid fusion | ✅ Yes |
| `src/retrieval/rrf.py` | ACTIVE_RUNTIME | Reciprocal Rank Fusion | ✅ Yes |
| `src/retrieval/reranker.py` | ACTIVE_RUNTIME | Metadata-aware cross-encoder reranking | ✅ Yes |
| `src/retrieval/service.py` | ACTIVE_RUNTIME | EvidenceRetriever service facade | ✅ Yes |

---

## configs/ — Configuration Files

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `configs/default.yaml` | ACTIVE_RUNTIME | **Authoritative** centralized configuration (paths, models, retrieval params) | ✅ Yes |
| `configs/scope.yaml` | ACTIVE_RUNTIME | Clinical scope definition + document metadata (used by chunker) | ✅ Yes |
| `configs/page_scope.yaml` | ACTIVE_RUNTIME | Page-range scoping for section detection (used by section_detection.py) | ✅ Yes |

> **Note:** `scope.yaml` and `page_scope.yaml` serve distinct purposes. `scope.yaml` defines clinical scope boundaries and document metadata for chunk building. `page_scope.yaml` defines page-level inclusion/exclusion ranges for section detection. Both are required.

---

## data/ — Evidence Data Artifacts

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `data/README.md` | DOCUMENTATION | Data directory documentation | ✅ Yes |
| `data/raw/nice_ng136.pdf` | ACTIVE_RUNTIME | Official NICE NG136 guideline PDF | ✅ Yes |
| `data/raw/who_hypertension.pdf` | ACTIVE_RUNTIME | Official WHO 2021 hypertension guideline PDF | ✅ Yes |
| `data/processed/chunks.jsonl` | ACTIVE_RUNTIME | 35 official evidence chunks (frozen Day 2) | ✅ Yes |
| `data/processed/final_embeddings.npz` | ACTIVE_RUNTIME | BGE-M3 1024-dim embeddings (frozen Day 2) | ✅ Yes |
| `data/processed/final_embedding_metadata.json` | ACTIVE_RUNTIME | Embedding metadata index | ✅ Yes |
| `data/processed/pages.jsonl` | ACTIVE_RUNTIME | Extracted PDF pages | ✅ Yes |
| `data/processed/page_inventory.csv` | ACTIVE_RUNTIME | Page inventory for ingestion | ✅ Yes |
| `data/processed/section_segments.jsonl` | ACTIVE_RUNTIME | Section boundary segments | ✅ Yes |
| `data/processed/reports/` | HISTORICAL | All historical benchmark/evaluation JSON reports | ✅ Yes (auditability) |
| `data/processed/archive/` | HISTORICAL | Chunk optimization experiment archives | ✅ Yes (auditability) |

---

## eval/ — Evaluation Datasets

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `eval/retrieval_eval.json` | EVALUATION | 40-query retrieval benchmark dataset | ✅ Yes |
| `eval/day4_safety_eval.json` | EVALUATION | Day 4 safety evaluation test cases | ✅ Yes |

---

## scripts/ — Pipeline & Evaluation Scripts

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `scripts/pipeline.py` | ACTIVE_RUNTIME | CLI entry point for all pipeline operations | ✅ Yes |
| `scripts/validate.py` | ACTIVE_RUNTIME | Artifact validation suite | ✅ Yes |
| `scripts/evaluate.py` | ACTIVE_RUNTIME | Retrieval benchmark evaluation | ✅ Yes |
| `scripts/smoke_api.py` | TEST | End-to-end API smoke test suite | ✅ Yes |
| `scripts/test_determinism.py` | TEST | Determinism audit script | ✅ Yes |
| `scripts/generate.py` | ACTIVE_RUNTIME | Standalone generation utility | ✅ Yes |
| `scripts/archive/` | HISTORICAL | Historical experiment scripts (BM25 diagnostics, reranker evaluation, chunk optimization) | ✅ Yes (auditability) |

---

## tests/ — Automated Test Suite

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `tests/test_alignment.py` | TEST | Task-evidence alignment tests | ✅ Yes |
| `tests/test_api.py` | TEST | FastAPI endpoint tests | ✅ Yes |
| `tests/test_bm25.py` | TEST | BM25 V2 retrieval tests | ✅ Yes |
| `tests/test_chunking.py` | TEST | Chunk integrity tests | ✅ Yes |
| `tests/test_embeddings.py` | TEST | Embedding pipeline tests | ✅ Yes |
| `tests/test_evidence_contract.py` | TEST | Evidence contract validation | ✅ Yes |
| `tests/test_grounding.py` | TEST | Grounding validation tests | ✅ Yes |
| `tests/test_ingestion.py` | TEST | Ingestion pipeline tests | ✅ Yes |
| `tests/test_metadata.py` | TEST | Metadata integrity tests | ✅ Yes |
| `tests/test_pipeline.py` | TEST | Pipeline orchestration tests | ✅ Yes |
| `tests/test_reliability.py` | TEST | Concurrency, timeout, singleton tests | ✅ Yes |
| `tests/test_reranker.py` | TEST | Cross-encoder reranker tests | ✅ Yes |
| `tests/test_retrieval.py` | TEST | Dense retrieval tests | ✅ Yes |
| `tests/test_rrf.py` | TEST | RRF fusion tests | ✅ Yes |
| `tests/test_safety.py` | TEST | Safety guardrail tests | ✅ Yes |
| `tests/test_traceability.py` | TEST | Citation traceability tests | ✅ Yes |

---

## frontend/ — Next.js 15 Clinical Interface

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `frontend/package.json` | BUILD | NPM dependencies and scripts | ✅ Yes |
| `frontend/package-lock.json` | BUILD | Locked dependency versions | ✅ Yes |
| `frontend/next.config.js` | BUILD | Next.js configuration (standalone output) | ✅ Yes |
| `frontend/tsconfig.json` | BUILD | TypeScript configuration | ✅ Yes |
| `frontend/next-env.d.ts` | BUILD | Next.js type declarations | ✅ Yes |
| `frontend/app/page.tsx` | ACTIVE_RUNTIME | Main page component with query/response state | ✅ Yes |
| `frontend/app/layout.tsx` | ACTIVE_RUNTIME | Root layout | ✅ Yes |
| `frontend/app/globals.css` | ACTIVE_RUNTIME | Design system (glassmorphism, status badges, evidence panel) | ✅ Yes |
| `frontend/components/Header.tsx` | ACTIVE_RUNTIME | Header with guideline badges | ✅ Yes |
| `frontend/components/QueryInput.tsx` | ACTIVE_RUNTIME | Query input with sample queries and loading stages | ✅ Yes |
| `frontend/components/AnswerCard.tsx` | ACTIVE_RUNTIME | Answer display with status-aware rendering | ✅ Yes |
| `frontend/components/ClaimsList.tsx` | ACTIVE_RUNTIME | Claims list with citation chips | ✅ Yes |
| `frontend/components/ConfidenceBadge.tsx` | ACTIVE_RUNTIME | Confidence level badge | ✅ Yes |
| `frontend/components/StatusBadge.tsx` | ACTIVE_RUNTIME | Status pill badge (all 9 states) | ✅ Yes |
| `frontend/components/EvidencePanel.tsx` | ACTIVE_RUNTIME | Evidence provenance panel with chunk drill-down | ✅ Yes |
| `frontend/lib/api.ts` | ACTIVE_RUNTIME | Typed API client | ✅ Yes |
| `frontend/types/index.ts` | ACTIVE_RUNTIME | TypeScript type definitions mirroring backend contracts | ✅ Yes |
| `frontend/public/` | BUILD | Static assets directory | ✅ Yes |

---

## docs/ — Project Documentation

| File | Classification | Purpose | Final Submission |
|---|---|---|---|
| `docs/architecture.md` | DOCUMENTATION | System architecture overview | ✅ Yes |
| `docs/pipeline.md` | DOCUMENTATION | Pipeline design documentation | ✅ Yes |
| `docs/api.md` | DOCUMENTATION | REST API specification | ✅ Yes |
| `docs/deployment.md` | DOCUMENTATION | Local execution and operations guide | ✅ Yes |
| `docs/frontend.md` | DOCUMENTATION | Frontend architecture and RTL guide | ✅ Yes |
| `docs/user_journey.md` | DOCUMENTATION | User journey mapping | ✅ Yes |
| `docs/day2_retrieval_decision.md` | DOCUMENTATION | Day 2 retrieval design decisions | ✅ Yes |
| `docs/day3_grounding_validation.md` | DOCUMENTATION | Day 3 grounding validation report | ✅ Yes |
| `docs/day4_safety_evaluation.md` | DOCUMENTATION | Day 4 safety guardrails evaluation | ✅ Yes |
| `docs/day4_failure_analysis.md` | DOCUMENTATION | Day 4 failure mode analysis | ✅ Yes |
| `docs/day5_stability_report.md` | DOCUMENTATION | Day 5 stability and reliability report | ✅ Yes |
| `docs/final_release_report.md` | DOCUMENTATION | Final release candidate report | ✅ Yes |
| `docs/final_demo_script.md` | DOCUMENTATION | Live demonstration script | ✅ Yes |
| `docs/final_submission_checklist.md` | DOCUMENTATION | Release gate checklist | ✅ Yes |
| `docs/final_repository_audit.md` | DOCUMENTATION | This audit document | ✅ Yes |
| `docs/archive/` | HISTORICAL | Archived draft documentation | ✅ Yes |

---

## Excluded from Submission (LOCAL_ONLY)

| Path | Reason | Safe to Delete from Machine? |
|---|---|---|
| `.venv/` | Local Python virtual environment | ❌ Do NOT delete — user needs it |
| `__pycache__/` | Python bytecode cache | Gitignored, auto-regenerated |
| `.pytest_cache/` | Pytest cache | Gitignored, auto-regenerated |
| `.vscode/` | IDE settings | Gitignored |
| `.next/` | Next.js build cache | Gitignored |
| `node_modules/` | NPM packages | Gitignored, regenerated via `npm install` |
| `.env` | Live API keys and secrets | Gitignored, user-specific |

All above are correctly excluded by `.gitignore`.

---

## Summary Statistics

| Category | Count |
|---|---|
| ACTIVE_RUNTIME files | ~50 |
| BUILD files | ~12 |
| TEST files | ~18 |
| EVALUATION files | 2 |
| DOCUMENTATION files | ~16 |
| HISTORICAL (preserved for audit) | ~20 |
| LOCAL_ONLY (gitignored) | 7 directories |
