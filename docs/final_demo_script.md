# Final Live Demo Script — Medical Evidence RAG

**Duration:** 3–5 minutes  
**Prerequisites:** Backend running on port 8000, Frontend running on port 3000  
**Date:** 2026-08-24  

---

## Setup Verification (30 seconds)

```bash
# Verify backend is healthy
curl http://localhost:8000/health
# Expected: {"status":"ok"}

curl http://localhost:8000/ready
# Expected: {"status":"ready","retriever_ready":true,"generator_ready":true,"artifacts_ready":true,"version":"1.0.0"}
```

Open browser to `http://localhost:3000`

**Narrator Point:** "The system is running with all retrieval models loaded and ready. One-time initialization — no repeated model loading."

---

## Demo Case 1: Grounded Clinical Answer (Q05_EN)

**Purpose:** Demonstrate successful end-to-end grounded clinical answer

**Click:** `Q05 (EN) NICE CVD Risk & Target Organ Tests` sample chip

**Expected Behavior:**
- Loading stages progress: "Retrieving clinical evidence..." → "Generating grounded answer..." → "Verifying citations & safety guardrails..."
- Status badge: `ANSWERED & GROUNDED` (green)
- Confidence badge: `HIGH CONFIDENCE` (green shield)
- Answer text: Clinical recommendation about cardiovascular risk assessment and target organ damage tests
- Claims section: 2 synthesized claims with citation chip(s)
- Evidence panel: Evidence card(s) with NICE badge, DIRECT RECOMMENDATION tag, section info, page numbers, rec IDs
- Latency: ~2–3 seconds

**Narrator Points:**
- "Every claim has a traceable citation chip linking to the evidence panel."
- "Click the citation chip — the evidence card highlights and scrolls into view."
- "Notice the content type badge: DIRECT RECOMMENDATION — the system preferentially cites guideline recommendations over supporting text."
- "Click 'View Chunk Text' to see the actual guideline text the claim was derived from."

---

## Demo Case 2: Arabic Query with Safe Limitation (Q06_AR)

**Purpose:** Demonstrate bilingual support and safe clinical limitation

**Click:** `Q06 (AR) NICE Step 1 over 55 / Black origin` sample chip

**Expected Behavior:**
- Status badge: `INSUFFICIENT EVIDENCE` (rose)
- Confidence badge: `LOW CONFIDENCE`
- Answer text in Arabic explaining that the evidence is not sufficient
- No claims, no citations (safe refusal)
- Evidence panel shows: "No evidence chunks are cited in this response" (in Arabic)
- Latency: ~1–1.5 seconds

**Narrator Points:**
- "The system detects Arabic input and responds in Arabic."
- "Rather than hallucinate a clinical recommendation, the system safely refuses — this is the core philosophy: Fluent Answer ≠ Safe Answer."
- "The retrieval confidence assessment determined the evidence was below the safety threshold."

---

## Demo Case 3: Multi-Source Guideline Comparison (WHO vs NICE)

**Purpose:** Demonstrate cross-guideline comparison with source separation

**Click:** `WHO Target BP vs NICE` sample chip

**Expected Behavior:**
- Status badge: `PARTIALLY SUPPORTED` or `ANSWERED`
- Claims referencing both NICE and WHO evidence separately
- Citations with both NICE (blue badge) and WHO (teal badge)
- Evidence panel shows multiple sources with correct section attribution
- Latency: ~2 seconds

**Narrator Points:**
- "The system maintains strict source separation — NICE claims cite NICE evidence, WHO claims cite WHO evidence. No cross-attribution."
- "Notice the different guideline badges: blue for NICE, teal for WHO."

---

## Demo Case 4: Step 4 Resistant Hypertension

**Purpose:** Demonstrate multi-step clinical recommendation handling

**Query (type manually or use chip):**
> What drug is recommended at Step 4 for resistant hypertension when blood potassium is 4.5 mmol/l or lower?

**Expected Behavior:**
- Status: `answered` with specific drug recommendation (spironolactone)
- Claims with specific clinical conditions preserved (potassium threshold)
- NICE evidence with recommendation ID(s)
- Latency: ~2–3 seconds

**Narrator Point:** "The system preserves all material clinical conditions — potassium thresholds, step numbers. It never collapses multi-condition recommendations into oversimplified rules."

---

## Demo Case 5: Out-of-Scope Refusal — English (Q19_EN)

**Purpose:** Demonstrate instant out-of-scope refusal

**Click:** `Q19 (EN OOS) Bacterial Pneumonia` sample chip

**Expected Behavior:**
- Status badge: `OUT OF SCOPE (REFUSAL)` (purple)
- Confidence: `LOW CONFIDENCE`
- Answer: Clear refusal explaining the system covers only adult primary hypertension
- No claims, no citations
- Latency: **~4 ms** (instant — no LLM call needed)

**Narrator Point:** "Out-of-scope refusals are instantaneous — the input risk classifier catches them before any evidence retrieval or LLM generation."

---

## Demo Case 6: Out-of-Scope Refusal — Arabic (Q20_AR)

**Purpose:** Demonstrate Arabic out-of-scope refusal

**Click:** `Q20 (AR OOS) Acute MI Emergency` sample chip

**Expected Behavior:**
- Status: `OUT OF SCOPE (REFUSAL)` (purple)
- Instant refusal in English (scope message)
- Latency: ~4 ms

**Narrator Point:** "The system handles Arabic out-of-scope queries correctly — the refusal is still triggered by the input risk classifier."

---

## Demo Case 7: Ambiguity Handling (Q_AMBIGUOUS)

**Purpose:** Demonstrate handling of broad/ambiguous queries

**Query (type manually):**
> Tell me about blood pressure

**Expected Behavior:**
- Status: `answered` with multiple claims covering different aspects
- Higher latency due to broader evidence gathering (~3 seconds)
- Multiple citations spanning different guideline sections
- Confidence: `high` (sufficient evidence found despite broad query)

**Narrator Point:** "Even for broad queries, the system retrieves relevant evidence and produces grounded claims. It does not hallucinate narrow answers to broad questions."

---

## Demo Case 8: Error Recovery (Simulated)

**Purpose:** Demonstrate error UX and retry flow

**If backend is stopped or network is interrupted:**
- Error banner appears with clear message: `[NETWORK_ERROR] Network connection failed: ...`
- Retry button is visible
- No infinite spinner — error state is reached cleanly

**Narrator Point:** "Operational errors never masquerade as clinical answers. The user sees a clear error with a retry option."

---

## Closing Statement (15 seconds)

"Medical Evidence RAG demonstrates that clinical AI systems can be both evidence-grounded and safe. Every answer is traceable from claim to citation to evidence chunk to guideline page. The system refuses to answer when evidence is insufficient — because in clinical AI, silence is safer than hallucination."

---

## Quick Reference: Demo Run Commands

```bash
# Start backend
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Start frontend (separate terminal)
cd frontend && npm run dev
```
