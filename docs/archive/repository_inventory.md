# Repository Inventory & Artifact Audit

**Project:** `medical-evidence-rag`  
**Date:** 2026-08-19  
**Audit Scope:** Complete repository filesystem, module dependencies, historical artifacts, and production readiness.

---

## 1. Directory Tree Overview

```
medical-evidence-rag/
├── configs/
│   ├── page_scope.yaml
│   └── scope.yaml
├── data/
│   ├── inspection_random_pages.txt
│   ├── processed/
│   │   ├── bm25_diagnostic_console.txt
│   │   ├── bm25_v1_diagnostic.json
│   │   ├── bm25_v2_comparison.json
│   │   ├── bm25_v2_console.txt
│   │   ├── chunk_optimization/ (6 subdirs)
│   │   ├── chunk_optimization_v2/ (11 subdirs A-K)
│   │   ├── chunk_optimization_report.json
│   │   ├── chunk_optimization_report_v2.json
│   │   ├── chunks.jsonl
│   │   ├── day2_eval_console.txt
│   │   ├── day2_final_evaluation.json
│   │   ├── day2_retrieval_final_report.json
│   │   ├── embedding_benchmark.json
│   │   ├── final_embeddings.npz
│   │   ├── final_embedding_metadata.json
│   │   ├── pages.jsonl
│   │   ├── page_inventory.csv
│   │   ├── reranker_report.json
│   │   ├── retrieval_report.json
│   │   └── section_segments.jsonl
│   └── raw/
│       ├── nice_ng136.pdf
│       └── who_hypertension.pdf
├── docs/
│   └── day2_retrieval_decision.md
├── eval/
│   └── retrieval_eval.json
├── scripts/
│   ├── build_chunks.py
│   ├── build_embeddings.py
│   ├── build_page_inventory.py
│   ├── build_section_inventory.py
│   ├── diagnose_bm25.py
│   ├── evaluate_bm25_v2.py
│   ├── evaluate_day2_final.py
│   ├── evaluate_hybrid.py
│   ├── evaluate_reranker.py
│   ├── evaluate_retrieval.py
│   ├── inspect_topk.py
│   ├── retrieve.py
│   ├── run_chunk_optimization.py
│   ├── validate_chunks.py
│   ├── validate_embeddings.py
│   └── validate_metadata.py
├── src/
│   ├── embeddings/
│   │   ├── benchmark.py
│   │   ├── build_final.py
│   │   └── model.py
│   ├── ingestion/
│   │   ├── chunker.py
│   │   ├── clean.py
│   │   ├── models.py
│   │   ├── section.py
│   │   └── section_detection.py
│   └── retrieval/
│       ├── bm25.py
│       ├── hybrid_retriever.py
│       ├── reranker.py
│       ├── retriever.py
│       └── rrf.py
├── tests/
│   └── test_retrieval.py
├── conftest.py
└── README.md
```

---

## 2. Comprehensive File-by-File Inventory

| File Path | Role / Description | Category | Status | Action Plan |
| :--- | :--- | :--- | :--- | :--- |
| **Root** | | | | |
| `README.md` | Main repository documentation | Documentation | Stale (Empty) | Rewrite completely for production |
| `conftest.py` | Pytest path resolution | Test Config | Active | Keep & maintain |
| `.gitignore` | Git ignore rules | Config | Missing | Create production `.gitignore` |
| `.env.example` | Environment variables template | Config | Missing | Create `.env.example` |
| `requirements.txt` | Python package dependencies | Dependencies | Missing | Create pinned `requirements.txt` |
| `configs/scope.yaml` | Clinical scope and source document URLs | Config | Active | Keep & centralize with typed settings |
| `configs/page_scope.yaml` | Eligible page ranges per document | Config | Active | Keep & centralize |
| `configs/default.yaml` | Unified configuration (parameters & paths) | Config | Target | Create as single source of truth |
| **`data/raw/`** | | | | |
| `data/raw/nice_ng136.pdf` | Official NICE guideline PDF (52 pages) | Raw Data | Active / Protected | Keep (Do NOT modify/delete) |
| `data/raw/who_hypertension.pdf` | Official WHO guideline PDF (61 pages) | Raw Data | Active / Protected | Keep (Do NOT modify/delete) |
| **`data/processed/`** | | | | |
| `data/processed/pages.jsonl` | Extracted and cleaned PDF pages | Active Artifact | Active | Keep |
| `data/processed/page_inventory.csv` | Page-level character & line stats | Active Artifact | Active | Keep |
| `data/processed/section_segments.jsonl` | 66 segmented logical sections | Active Artifact | Active | Keep |
| `data/processed/chunks.jsonl` | 35 official chunks (Config K) | Active Artifact | Frozen / Active | Keep (Core Day 2 artifact) |
| `data/processed/final_embeddings.npz` | BGE-M3 (35, 1024) normalized matrix | Active Artifact | Frozen / Active | Keep (Core Day 2 artifact) |
| `data/processed/final_embedding_metadata.json` | Metadata for final embeddings | Active Artifact | Frozen / Active | Keep (Core Day 2 artifact) |
| `data/processed/day2_final_evaluation.json` | Full 6-strategy benchmark results | Report | Active Report | Move to `data/processed/reports/` |
| `data/processed/day2_retrieval_final_report.json` | Final Day 2 retrieval summary | Report | Active Report | Move to `data/processed/reports/` |
| `data/processed/bm25_v1_diagnostic.json` | Forensic diagnostic data for BM25 V1 | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/bm25_v2_comparison.json` | BM25 V1 vs V2 comparison report | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/chunk_optimization_report.json` | Day 1 chunk optimization metrics | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/chunk_optimization_report_v2.json` | Day 2 chunk optimization metrics | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/embedding_benchmark.json` | Day 1 embedding model benchmark | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/reranker_report.json` | Day 2 early reranker benchmark | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/retrieval_report.json` | Day 1 baseline retrieval report | Report | Historical Report | Move to `data/processed/reports/` |
| `data/processed/bm25_diagnostic_console.txt` | Console log dump | Temp / Log | Ephemeral | Safe to remove/clean |
| `data/processed/bm25_v2_console.txt` | Console log dump | Temp / Log | Ephemeral | Safe to remove/clean |
| `data/processed/day2_eval_console.txt` | Console log dump | Temp / Log | Ephemeral | Safe to remove/clean |
| `data/inspection_random_pages.txt` | Text extraction sample dump | Temp / Log | Ephemeral | Move to `data/processed/reports/` or archive |
| `data/processed/chunk_optimization/` | V1 exploratory chunks | Historical Data | Historical | Move to `data/processed/archive/` |
| `data/processed/chunk_optimization_v2/` | V2 exploratory chunks (A-K) | Historical Data | Historical | Move to `data/processed/archive/` |
| **`eval/`** | | | | |
| `eval/retrieval_eval.json` | Official 40-query benchmark dataset | Evaluation Data | Active / Protected | Keep (Do NOT modify/delete) |
| **`docs/`** | | | | |
| `docs/day2_retrieval_decision.md` | Day 2 retrieval freeze document | Documentation | Active / Protected | Keep & maintain links |
| `docs/architecture.md` | System architecture & data flow | Documentation | Target | Create comprehensive architecture guide |
| `docs/pipeline.md` | Step-by-step pipeline execution manual | Documentation | Target | Create pipeline documentation |
| `docs/production_readiness_audit.md` | Readiness checklist and audit | Documentation | Target | Create production audit report |
| `docs/repository_cleanup_report.md` | Refactoring report & Day 3 entrypoint | Documentation | Target | Create cleanup report |
| **`src/`** | | | | |
| `src/ingestion/models.py` | Data models for pages | Source Code | Active | Refactor & type annotate |
| `src/ingestion/section.py` | Data models for section blocks | Source Code | Active | Merge cleanly into models |
| `src/ingestion/clean.py` | PDF text cleaning rules | Source Code | Active | Keep & optimize |
| `src/ingestion/section_detection.py` | Header detection & section segmentation | Source Code | Active | Keep & optimize |
| `src/ingestion/chunker.py` | Section-aware chunking algorithm | Source Code | Active | Update default config to frozen K |
| `src/embeddings/model.py` | Embedding model wrapper | Source Code | Active | Update default to BGE-M3 |
| `src/embeddings/build_final.py` | Vector embedding builder | Source Code | Active | Integrate with pipeline |
| `src/embeddings/benchmark.py` | Embedding benchmark tool | Source Code | Historical | Keep modular |
| `src/retrieval/retriever.py` | Dense BGE-M3 retriever | Source Code | Active | Keep & connect to settings |
| `src/retrieval/bm25.py` | BM25Retriever & BM25RetrieverV2 | Source Code | Active | Keep & document V2 as default |
| `src/retrieval/rrf.py` | Reciprocal Rank Fusion implementation | Source Code | Active | Keep |
| `src/retrieval/hybrid_retriever.py` | Hybrid retriever (Dense + BM25 + RRF) | Source Code | Active | Enhance with precomputed vector loader |
| `src/retrieval/reranker.py` | CrossEncoder & MetadataAwareReranker | Source Code | Active | Keep (optimized predict_batch) |
| `src/config/settings.py` | Unified typed settings module | Source Code | Target | Create as single source of truth |
| `src/utils/` | Shared text, I/O, and logging utilities | Source Code | Target | Create modular utils package |
| **`scripts/`** | | | | |
| `scripts/build_page_inventory.py` | Stage 1 page extraction | Script | Active | Refactor to `scripts/build/` |
| `scripts/build_section_inventory.py` | Stage 2 section segmentation | Script | Active | Refactor to `scripts/build/` |
| `scripts/build_chunks.py` | Stage 3 chunk generation | Script | Active | Refactor to `scripts/build/` |
| `scripts/build_embeddings.py` | Stage 4 embedding builder | Script | Redundant (V1 bge-small) | Consolidate with `src/embeddings/build_final.py` |
| `scripts/validate_chunks.py` | Chunk structural validator | Script | Active | Refactor to `scripts/validate/` |
| `scripts/validate_metadata.py` | Metadata traceability validator | Script | Active | Refactor to `scripts/validate/` |
| `scripts/validate_embeddings.py` | Embedding matrix validator | Script | Active | Refactor to `scripts/validate/` |
| `scripts/retrieve.py` | CLI query tool | Script | Active | Refactor to `scripts/inspect/` |
| `scripts/inspect_topk.py` | Multi-query inspection tool | Script | Active | Refactor to `scripts/inspect/` |
| `scripts/evaluate_retrieval.py` | Dense baseline evaluator | Script | Historical | Refactor to `scripts/evaluate/` |
| `scripts/evaluate_reranker.py` | Early reranker evaluator | Script | Historical | Refactor to `scripts/evaluate/` |
| `scripts/evaluate_hybrid.py` | Early hybrid evaluator | Script | Historical | Refactor to `scripts/evaluate/` |
| `scripts/evaluate_day2_final.py` | Official 6-strategy benchmark runner | Script | Active | Refactor to `scripts/evaluate/` |
| `scripts/diagnose_bm25.py` | Forensic diagnostic tool | Script | Historical | Refactor to `scripts/archive/` |
| `scripts/evaluate_bm25_v2.py` | BM25 V1 vs V2 evaluator | Script | Historical | Refactor to `scripts/evaluate/` |
| `scripts/run_chunk_optimization.py` | Chunk optimization search grid | Script | Historical | Refactor to `scripts/archive/` |
| `scripts/pipeline.py` | Canonical CLI pipeline runner | Script | Target | Create unified CLI entrypoint |
| **`tests/`** | | | | |
| `tests/test_retrieval.py` | Day 2 regression tests (9 tests) | Test Suite | Active | Expand into modular unit & integration tests |

---

## 3. Findings & Technical Debt Summary

1. **Scattered Configuration:**
   - Document metadata was split across `configs/scope.yaml` and `configs/page_scope.yaml`.
   - Chunk parameters were hard-coded in `DEFAULT_CHUNKING_CONFIG` (target=600 instead of frozen target=700).
   - Embedding models had different defaults across modules (`bge-small-en-v1.5` in `src/embeddings/model.py` vs `bge-m3` in `src/embeddings/build_final.py`).
2. **Scripts Organization:**
   - 16 scripts sat in the root of `scripts/` mixing production builds, ad-hoc evaluations, and one-off diagnostic tools.
3. **Missing Production Essentials:**
   - No `configs/default.yaml`, no `requirements.txt`, no `.env.example`, no `.gitignore`, no `README.md`.
4. **Data Artifact Separation:**
   - Reports, raw diagnostic dumps, and historical chunk experiments were mixed inside `data/processed/`.

---

## 4. Refactoring Action Plan

1. **Centralize Settings:** Create `src/config/settings.py` and `configs/default.yaml` as the single source of truth for all paths, model IDs, hyperparameters, and thresholds.
2. **Create Modular Utilities:** Implement `src/utils/io.py`, `src/utils/text.py`, and `src/utils/logging.py`.
3. **Structure Data Artifacts:** Organize `data/processed/reports/` and `data/processed/archive/` while keeping official artifacts at the top level of `data/processed/`.
4. **Structure Scripts:** Categorize into `scripts/build/`, `scripts/evaluate/`, `scripts/validate/`, `scripts/inspect/`, and `scripts/archive/`.
5. **Implement Canonical Pipeline CLI:** Provide `scripts/pipeline.py` (`python -m scripts.pipeline ...`) supporting all operations (`ingest`, `build-chunks`, `build-embeddings`, `validate`, `evaluate`, `retrieve`, `status`, `all`).
6. **Modularize Test Suite:** Create targeted unit tests in `tests/` covering ingestion, chunking, embeddings, BM25, RRF, hybrid retrieval, reranking, metadata, traceability, and end-to-end smoke tests.
7. **Complete Documentation:** Produce `README.md`, `docs/architecture.md`, `docs/pipeline.md`, `docs/production_readiness_audit.md`, and `docs/repository_cleanup_report.md`.
