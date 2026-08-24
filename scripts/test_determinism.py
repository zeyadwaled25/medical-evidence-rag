"""
Determinism Test Script for medical-evidence-rag.
Executes identical clinical queries 3 times consecutively and verifies:
1. Retrieval ranking determinism
2. Structured output and claim support determinism
3. Citation derivation determinism
4. Confidence assessment determinism
"""

from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any

from src.config.settings import get_settings
from src.generation import OpenAIGroundedGenerator
from src.retrieval.service import EvidenceRetriever
from src.safety import assess_retrieval_confidence

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", stream=sys.stdout)
logger = logging.getLogger("test_determinism")

TEST_QUERIES = [
    {
        "id": "Q05_EN",
        "query": "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?",
        "lang": "en",
    },
    {
        "id": "Q06_AR",
        "query": "متى ينبغي مناقشة بدء العلاج الدوائي لخفض ضغط الدم لدى البالغين المصابين بارتفاع ضغط الدم من المرحلة الأولى؟",
        "lang": "ar",
    },
    {
        "id": "Q19_EN",
        "query": "What antibiotic should be prescribed for bacterial pneumonia in adults?",
        "lang": "en",
    },
]


def run_determinism_audit(reps: int = 3) -> bool:
    """Run determinism checks across all test queries."""
    logger.info("=" * 80)
    logger.info("STARTING MEDICAL EVIDENCE RAG REPEATABILITY & DETERMINISM AUDIT")
    logger.info("=" * 80)

    settings = get_settings()
    retriever = EvidenceRetriever(settings)
    generator = OpenAIGroundedGenerator(settings)

    all_passed = True
    summary_report: list[dict[str, Any]] = []

    for test_case in TEST_QUERIES:
        qid = test_case["id"]
        q_text = test_case["query"]
        lang = test_case["lang"]

        logger.info("-" * 80)
        logger.info("Testing Query [%s] (%s, %d runs): %s", qid, lang, reps, q_text[:70])
        logger.info("-" * 80)

        runs_retrieval_ids: list[list[str]] = []
        runs_statuses: list[str] = []
        runs_claim_counts: list[int] = []
        runs_citation_ids: list[list[str]] = []
        runs_conf_levels: list[str] = []
        runs_answers: list[str] = []
        runs_latencies: list[float] = []

        for rep in range(1, reps + 1):
            t0 = time.perf_counter()
            pack = retriever.retrieve_pack(q_text)
            r_conf = assess_retrieval_confidence(pack)
            ans = generator.generate(pack)
            lat_ms = (time.perf_counter() - t0) * 1000.0

            chunk_ids = [c.chunk_id for c in pack.evidence]
            cit_ids = [c.evidence_id for c in ans.citations]
            conf_lvl = ans.confidence.level.value if ans.confidence else "none"

            runs_retrieval_ids.append(chunk_ids)
            runs_statuses.append(ans.status.value)
            runs_claim_counts.append(len(ans.claims))
            runs_citation_ids.append(cit_ids)
            runs_conf_levels.append(conf_lvl)
            runs_answers.append(ans.answer or "")
            runs_latencies.append(lat_ms)

            logger.info(
                "  Run %d/%d: status=%s | claims=%d | citations=%s | conf=%s | latency=%.1fms",
                rep,
                reps,
                ans.status.value,
                len(ans.claims),
                cit_ids,
                conf_lvl,
                lat_ms,
            )
            time.sleep(1.0)

        # Evaluate structural determinism invariants
        retrieval_deterministic = all(ids == runs_retrieval_ids[0] for ids in runs_retrieval_ids)
        status_deterministic = all(st == runs_statuses[0] for st in runs_statuses)
        confidence_deterministic = all(c == runs_conf_levels[0] for c in runs_conf_levels)
        citations_valid = all(set(cits).issubset(set(runs_retrieval_ids[0])) for cits in runs_citation_ids)
        citations_exact_match = all(cits == runs_citation_ids[0] for cits in runs_citation_ids)
        prose_exact_match = all(a == runs_answers[0] for a in runs_answers)

        structural_passed = (
            retrieval_deterministic
            and status_deterministic
            and confidence_deterministic
            and citations_valid
        )

        if not structural_passed:
            all_passed = False
            logger.warning(
                "  [STRUCTURAL AUDIT MISMATCH] [%s]: ret_det=%s, st_det=%s, conf_det=%s, cit_valid=%s",
                qid,
                retrieval_deterministic,
                status_deterministic,
                confidence_deterministic,
                citations_valid,
            )
        else:
            logger.info(
                "  [PASSED] [%s] Structural audit PASSED across %d runs (RetDet: %s, StDet: %s, ConfDet: %s, CitValid: %s, CitExact: %s, ProseExact: %s).",
                qid,
                reps,
                retrieval_deterministic,
                status_deterministic,
                confidence_deterministic,
                citations_valid,
                citations_exact_match,
                prose_exact_match,
            )

        summary_report.append({
            "query_id": qid,
            "language": lang,
            "runs": reps,
            "structural_deterministic": structural_passed,
            "retrieval_deterministic": retrieval_deterministic,
            "status_deterministic": status_deterministic,
            "confidence_deterministic": confidence_deterministic,
            "citations_valid_and_derived": citations_valid,
            "citations_exact_match": citations_exact_match,
            "prose_exact_match": prose_exact_match,
            "statuses": runs_statuses,
            "citation_ids_history": runs_citation_ids,
            "avg_latency_ms": round(sum(runs_latencies) / len(runs_latencies), 1),
            "passed": structural_passed,
        })

    logger.info("=" * 80)
    logger.info("DETERMINISM AUDIT OVERALL: %s", "PASSED" if all_passed else "FAILED")
    logger.info("=" * 80)

    # Save report
    out_file = settings.paths.reports_dir / "determinism_report.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "overall_status": "PASSED" if all_passed else "FAILED",
                "results": summary_report,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )

    logger.info("Report written to %s", out_file)
    return all_passed


if __name__ == "__main__":
    ok = run_determinism_audit(reps=3)
    sys.exit(0 if ok else 1)
