# Medical Evidence RAG (Adult Primary Hypertension)

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Next.js 15](https://img.shields.io/badge/next.js-15.1-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-teal.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-86%20passed%20(100%25)-brightgreen.svg)]()
[![Build](https://img.shields.io/badge/frontend-build%20passing-brightgreen.svg)]()

Production-grade, evidence-grounded Clinical Decision Support RAG system specialized in **Adult Primary Hypertension** clinical guidelines, strictly adhering to authoritative recommendations from:
- **NICE NG136:** *Hypertension in adults: diagnosis and management* (UK National Institute for Health and Care Excellence)
- **WHO Hypertension Guideline:** *Guideline for the pharmacological treatment of hypertension in adults* (World Health Organization)

---

## 1. Core Philosophy: *"Fluent Answer != Safe Answer"*

In clinical decision support, fluency without verifiable evidence creates severe patient safety risks. The system strictly enforces:
1. **Zero Fabricated Citations:** Citations are constructed strictly by the deterministic backend from verified `EvidenceChunk` metadata (`document_name`, `organization`, `section_number`, `section_title`, `page_numbers`, `recommendation_ids`, `content_type`). The LLM never invents citation metadata.
2. **Structural Grounding & Claim Verification:** Every synthesized claim is verified against retrieved chunks. Unaligned recommendations, source cross-attributions, or missing primary evidence trigger explicit safe downgrades (`partially_supported` or `insufficient_evidence`).
3. **Operational Error vs Clinical Insufficiency Separation:** Provider failures (`generation_error`), network disruptions, or timeouts never masquerade as clinical judgments (`insufficient_evidence`).
4. **Important Clinical Condition Preservation:** Multi-condition recommendations (potassium thresholds, age constraints, CVD risk factors) are preserved and never oversimplified.

---

## 2. System Architecture

```mermaid
flowchart TD
    User["Clinical User / Practitioner"] <-->|HTTP / JSON (Dual EN/AR)| Frontend["Next.js 15 Frontend<br/>(Port 3000)"]
    Frontend <-->|REST API| FastAPI["FastAPI Application<br/>(Port 8000)"]

    subgraph BackendLayer ["FastAPI Service Layer (api/)"]
        FastAPI --> Middleware["RequestID & CORS Middleware"]
        Middleware --> Routes["API Routes (api/routes.py)"]
        Routes --> Endpoints["/health | /ready | /api/v1/query | /api/v1/evidence/{id}"]
        Endpoints --> Deps["Service Singletons (api/dependencies.py)"]
    end

    subgraph FrozenCore ["Frozen RAG Core (src/)"]
        Deps --> G1["Guardrail 1: Input Risk Classifier (src/safety.py)"]
        G1 --> Ret["EvidenceRetriever (Dense BGE-M3 + BM25 V2 + RRF + Cross-Encoder)"]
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

## 3. Quick Start (Local Setup)

### Prerequisites
- Python 3.10+
- Node.js 18+ (Node 20+ recommended) and npm

### Step 1: Clone Repository & Configure Environment
```bash
# Copy template environment file
cp .env.example .env
```
Ensure your `.env` contains valid LLM provider credentials:
```bash
OPENAI_API_KEY=your_gemini_or_openai_key
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
GENERATION_MODEL=gemini-3.5-flash-lite
```

### Step 2: Backend Setup
```bash
# Create and activate virtual environment
python -m venv .venv
# On Linux/macOS:
source .venv/bin/activate
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Start FastAPI backend (port 8000)
uvicorn api.main:app --host 0.0.0.0 --port 8000
```
- Swagger API Docs: `http://localhost:8000/docs`
- Health Probe: `http://localhost:8000/health`
- Readiness Probe: `http://localhost:8000/ready`

### Step 3: Frontend Setup (in a separate terminal)
```bash
cd frontend
npm install
npm run dev
```
- Access Clinical Web UI at `http://localhost:3000`

To test the production build:
```bash
cd frontend
npm run build
npm start
```

---

## 4. Repository Structure

```
medical-evidence-rag/
├── api/                  # FastAPI REST endpoints, schemas, errors, dependencies
│   ├── dependencies.py   # Thread-safe singleton service manager
│   ├── errors.py         # Standardized API exceptions & error sanitization
│   ├── main.py           # Application factory, lifespan, CORS, middleware
│   ├── routes.py         # Clinical query & evidence retrieval endpoints
│   └── schemas.py        # Pydantic request/response data contracts
├── configs/              # System configuration
│   ├── default.yaml      # Authoritative pipeline configuration
│   ├── scope.yaml        # Clinical scope definition & document metadata
│   └── page_scope.yaml   # Page range scoping for section segmentation
├── data/
│   ├── raw/              # NICE NG136 & WHO 2021 guideline PDFs
│   └── processed/        # Frozen runtime artifacts (chunks, embeddings)
│       ├── chunks.jsonl
│       ├── final_embeddings.npz
│       ├── final_embedding_metadata.json
│       ├── pages.jsonl
│       ├── page_inventory.csv
│       ├── section_segments.jsonl
│       ├── reports/      # Historical benchmark reports (preserved for audit)
│       └── archive/      # Optimization archives
├── docs/                 # Authoritative documentation suite
├── eval/                 # Evaluation & safety benchmark datasets
├── frontend/             # Next.js 15 TypeScript glassmorphism UI
│   ├── app/              # App router (page.tsx, layout.tsx, globals.css)
│   ├── components/       # UI components (AnswerCard, EvidencePanel, ClaimsList, etc.)
│   ├── lib/              # Typed API client with cancellation & retry
│   └── types/            # TypeScript contracts mirroring backend schemas
├── scripts/              # Pipeline operations & CLI tools
│   ├── pipeline.py       # Master CLI entrypoint
│   ├── validate.py       # Artifact validation suite
│   ├── evaluate.py       # Retrieval benchmark evaluator
│   ├── smoke_api.py      # E2E API benchmark smoke test
│   ├── test_determinism.py # Multi-run determinism audit
│   └── archive/          # Historical experiment scripts
├── src/                  # Frozen RAG Core Implementation
│   ├── alignment.py      # Task-evidence alignment layer
│   ├── embeddings.py     # BGE-M3 embedding utilities
│   ├── evaluation.py     # Evaluation metrics calculation
│   ├── evidence.py       # Frozen data contracts (EvidenceChunk, GroundedAnswer)
│   ├── generation.py     # Grounded generator with multi-stage guardrails
│   ├── grounding.py      # Day 3 structural grounding & claim validation
│   ├── safety.py         # Day 4 safety guardrails (risk, confidence, verifiers)
│   ├── utils.py          # Shared helper utilities
│   ├── config/           # Typed settings & YAML loader
│   ├── ingestion/        # Document ingestion & section-aware chunker
│   └── retrieval/        # Hybrid retriever (Dense + BM25 V2 + RRF + Cross-Encoder)
├── tests/                # Comprehensive automated test suite (86 tests)
├── .env.example          # Environment variable template
├── .gitignore            # Clean git exclusion rules
├── conftest.py           # Pytest session-scoped fixtures
├── README.md             # Project documentation
└── requirements.txt      # Python dependencies manifest
```

---

## 5. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Liveness probe (`{"status": "ok"}`) |
| `GET` | `/ready` | Readiness probe verifying models, embeddings, and artifacts |
| `POST` | `/api/v1/query` | Execute grounded clinical query with multi-stage guardrails |
| `GET` | `/api/v1/evidence/{chunk_id}` | Retrieve official traceable chunk metadata and text |

### Example Query Request
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the recommended first-line medication for hypertension in a 45-year-old non-Black patient?"}'
```

---

## 6. Pipeline CLI Commands

```bash
# 1. Check system artifacts and readiness
python -m scripts.pipeline status

# 2. Run all validation suites (chunks, metadata, embeddings)
python -m scripts.pipeline validate

# 3. Run complete test suite (86 tests)
pytest -v

# 4. Run determinism audit (3 consecutive runs per query)
python -m scripts.test_determinism

# 5. Run Day 5 End-to-End API Smoke Test (with backend running)
python -m scripts.pipeline api-smoke
```

---

## 7. Status Semantics

### Clinical Statuses
- `answered`: Fully grounded clinical answer with traceable citations.
- `partially_supported`: Some claims could not be fully verified against cited text.
- `insufficient_evidence`: Guideline evidence is insufficient to answer safely.
- `out_of_scope`: Query outside adult primary hypertension guidelines.
- `conflicting_evidence`: Guidelines contain contradictory recommendations.

### Operational Errors (Never Conflated with Clinical Statuses)
- `generation_error`: LLM provider failed after bounded retries.
- `request_timeout`: Request exceeded configured timeout limit.
- `service_not_ready`: Backend services or artifacts not initialized.
- `network_error`: Client connection failed.
- `internal_error`: Unhandled server exception (sanitized, zero stack traces exposed).

---

## 8. Determinism & Repeatability

- **Retrieval & Reranking:** **100% Deterministic** (Identical chunk IDs and ranking across repeated runs).
- **Evidence IDs & Citation Metadata:** **100% Deterministic** (Strict backend derivation).
- **Clinical Status & Calibrated Confidence:** **100% Deterministic**.
- **LLM Prose Generation:** Provider-dependent across runs; prose variations do not affect structured evidence or citation derivation.

---

## 9. Known Limitations

1. **Prose Variability:** Generated prose is not guaranteed to be byte-identical across runs due to LLM provider behavior. All structured outputs remain deterministic.
2. **Arabic Query Limitation (Q06_AR):** Arabic queries regarding NICE Step 1 treatment trigger retrieval confidence below safety thresholds, resulting in a safe `insufficient_evidence` refusal.
3. **Latency Characteristics:** In-scope queries typically respond in ~1.2s to 3.0s. Out-of-scope refusals are instant (~4ms). Broad/ambiguous queries may take ~3.0s to 4.5s.

---

## 10. Project Documentation Index

- [docs/final_release_report.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_release_report.md): **Final Submission Candidate Report**.
- [docs/final_demo_script.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_demo_script.md): **Rehearsed 3-5 Minute Live Demonstration Script**.
- [docs/final_submission_checklist.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_submission_checklist.md): **Submission & Release Gate Checklist**.
- [docs/final_repository_audit.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_repository_audit.md): **Repository Inventory & Audit Report**.
- [docs/deployment.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/deployment.md): **Local Execution & Operations Guide**.
- [docs/api.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/api.md): **API Specification & Error Contracts**.
- [docs/frontend.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/frontend.md): **Frontend Architecture & RTL Guide**.
- [docs/day4_safety_evaluation.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day4_safety_evaluation.md): **Day 4 Safety Evaluation Report**.
- [docs/day3_grounding_validation.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day3_grounding_validation.md): **Day 3 Grounding Validation Report**.
- [docs/day2_retrieval_decision.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day2_retrieval_decision.md): **Day 2 Retrieval Architecture Decision**.

---

## License

Confidential & Proprietary — Medical Evidence Assistant Hackathon.
