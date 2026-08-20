# Medical Evidence RAG (Adult Primary Hypertension)

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Next.js 15](https://img.shields.io/badge/next.js-15.1-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-teal.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-86%20passed%20(100%25)-brightgreen.svg)]()
[![Docker Ready](https://img.shields.io/badge/docker-ready-blue.svg)]()

Production-grade, evidence-grounded Clinical Decision Support RAG system specialized in **Adult Primary Hypertension** clinical guidelines, strictly adhering to authoritative recommendations from:
- **NICE NG136:** *Hypertension in adults: diagnosis and management* (UK National Institute for Health and Care Excellence)
- **WHO Hypertension Guideline:** *Guideline for the pharmacological treatment of hypertension in adults* (World Health Organization)

---

## 1. System Architecture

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

## 2. Quick Start

### A. Run with Docker Compose (Recommended)

```bash
# 1. Clone repository & configure environment
cp .env.example .env

# 2. Build and launch backend & frontend services
docker compose up --build -d

# 3. Access applications:
#    - Frontend UI: http://localhost:3000
#    - FastAPI Swagger Docs: http://localhost:8000/docs
#    - Health Probe: http://localhost:8000/health
```

### B. Run Locally without Docker

```bash
# 1. Backend Setup:
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install fastapi uvicorn httpx

# Start FastAPI backend (port 8000)
uvicorn api.main:app --host 0.0.0.0 --port 8000

# 2. Frontend Setup (in separate terminal):
cd frontend
npm install
npm run dev
# Access UI at http://localhost:3000
```

---

## 3. Pipeline CLI Commands

The canonical CLI entrypoint `python -m scripts.pipeline` manages all operations:

```bash
# 1. Check system artifacts and readiness
python -m scripts.pipeline status

# 2. Run all validation suites (chunks, metadata, embeddings)
python -m scripts.pipeline validate

# 3. Run Day 5 End-to-End API Smoke Test
python -m scripts.pipeline api-smoke

# 4. Retrieve clinical evidence for a query
python -m scripts.pipeline retrieve --query "What is the recommended first-line treatment for an adult under 55?" --top-k 5

# 5. Arabic clinical evidence retrieval
python -m scripts.pipeline retrieve --query "ما فئات الأدوية الثلاث التي توصي بها منظمة الصحة العالمية كخيارات أولية؟" --top-k 3

# 6. Run full retrieval benchmark (40 clinical queries)
python -m scripts.pipeline evaluate
```

---

## 4. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Basic liveness probe (`{"status": "ok"}`) |
| `GET` | `/ready` | Readiness probe verifying models, embeddings, and artifacts |
| `POST` | `/api/v1/query` | Execute grounded clinical query with multi-stage guardrails |
| `GET` | `/api/v1/evidence/{chunk_id}` | Retrieve official traceable chunk metadata and text |

### Example Query Request
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the recommended first-line antihypertensive medication for an adult under 55 without diabetes according to NICE?"}'
```

---

## 5. Verification & Testing

```bash
# Run complete test suite (86 tests: core, safety, grounding, API, reliability)
pytest -v

# Run determinism audit (3 runs per query)
python -m scripts.test_determinism

# Run static compilation check
python -m compileall src api scripts tests
```

---

## 6. Project Documentation Directory

- [docs/final_release_report.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_release_report.md): **Final Release Candidate Report (RC1)**.
- [docs/final_demo_script.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_demo_script.md): **Rehearsed 3-5 Minute Live Demonstration Script**.
- [docs/final_submission_checklist.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/final_submission_checklist.md): **Submission & Release Gate Checklist**.
- [docs/day5_stability_report.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day5_stability_report.md): Final Stability & Reliability Pass Report.
- [docs/api.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/api.md): Complete OpenAPI REST specification and error contracts.
- [docs/frontend.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/frontend.md): Frontend architecture, component hierarchy, and RTL guide.
- [docs/deployment.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/deployment.md): Docker, Docker Compose, and operations guide.
- [docs/day4_safety_evaluation.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day4_safety_evaluation.md): Day 4 safety evaluation and code freeze report.
- [docs/day4_failure_analysis.md](file:///d:/Ai%20Hackathon/medical-evidence-rag/docs/day4_failure_analysis.md): P0–P3 failure modes and mitigation taxonomy.

---

## License

Confidential & Proprietary — Medical Evidence Assistant Hackathon.
