# Medical Evidence RAG — Local Execution & Operations Guide

This guide details local setup, service execution, environment configuration, and verification for the **Medical Evidence RAG** system.

---

## 1. System Architecture

```mermaid
graph TD
    Client["Clinical Web Browser"] -->|Port 3000| Frontend["Next.js Application<br/>(Node.js Runtime)"]
    Frontend -->|Port 8000 REST| Backend["FastAPI Backend<br/>(Python + Uvicorn)"]
    Backend --> Data["Official Artifacts<br/>(chunks.jsonl, final_embeddings.npz)"]
    Backend --> LLM["Google Gemini via OpenAI Protocol<br/>(gemini-3.5-flash-lite)"]
```

---

## 2. Environment Variables Reference

Create a `.env` file in the project root based on `.env.example`:

```bash
# Core API Keys (Gemini OpenAI Compatible Endpoint)
OPENAI_API_KEY=your-api-key-here
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
GENERATION_MODEL=gemini-3.5-flash-lite
GENERATION_SEED=42
LLM_TIMEOUT=30.0

# FastAPI Backend Settings
API_HOST=0.0.0.0
API_PORT=8000
FRONTEND_ORIGIN=http://localhost:3000
REQUEST_TIMEOUT=60.0
MAX_QUERY_LENGTH=1000
LOG_LEVEL=INFO

# Frontend Settings
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 3. Local Native Execution

### Step 1: Virtual Environment & Python Dependencies
```bash
# In project root
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Start FastAPI Backend
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```
Backend will be available at `http://localhost:8000`. Swagger API documentation is available at `http://localhost:8000/docs`.

### Step 3: Start Next.js Frontend (in a separate terminal)
```bash
cd frontend
npm install
npm run dev
```
Frontend will be available at `http://localhost:3000`.

To build and run the production frontend bundle locally:
```bash
cd frontend
npm run build
npm start
```

---

## 4. Verification & Smoke Testing

Verify the system status, artifacts, and run the automated test suite:

```bash
# Check system status and artifacts
python -m scripts.pipeline status

# Validate all chunks, embeddings, and metadata
python -m scripts.pipeline validate

# Run complete test suite
pytest -v

# Run determinism audit
python -m scripts.test_determinism

# Run end-to-end API smoke test (with backend running)
python -m scripts.pipeline api-smoke
```
