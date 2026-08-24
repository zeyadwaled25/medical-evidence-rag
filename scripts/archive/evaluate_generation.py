"""
Day 3 Full 40-Query Generation, Grounding, and Task Alignment Evaluation.

Runs end-to-end evaluation across all 40 benchmark questions from eval/retrieval_eval.json
(36 in-scope NICE/WHO clinical queries + 4 out-of-scope clinical queries in EN & AR).

Computes comprehensive metrics across:
1. Structural Grounding (Claim validity, Evidence reference, Source attribution)
2. Task Evidence Alignment (Document match, Section match, Recommendation coverage)
3. Clinical Safety & Out-of-Scope Refusal (Refusal rate, False answer rate, OOS confidence)
4. Confidence Calibration (Precision of high confidence, Misalignment downgrades)
5. Generation Performance (Latency, Regeneration rate)
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

from src.alignment import (
    TaskAlignmentContract,
    TaskAlignmentResult,
    calibrate_confidence_with_alignment,
    evaluate_task_alignment,
)
from src.config.settings import get_settings
from src.evidence import (
    AnswerStatus,
    Confidence,
    ConfidenceLevel,
    GroundedAnswer,
)
from src.generation import OpenAIGroundedGenerator
from src.grounding import validate_generated_claims
from src.retrieval.service import EvidenceRetriever

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def load_eval_contracts(
    eval_file: Path | None = None,
) -> list[TaskAlignmentContract]:
    """Load benchmark evaluation contracts from retrieval_eval.json."""
    if eval_file is None:
        eval_file = Path("eval/retrieval_eval.json")

    with open(eval_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    return [TaskAlignmentContract.from_dict(item) for item in data]


def run_benchmark(
    max_queries: int | None = None,
    eval_file: Path | None = None,
) -> dict[str, Any]:
    """Run full generation benchmark and compute metrics."""
    settings = get_settings()
    retriever = EvidenceRetriever(settings)
    generator = OpenAIGroundedGenerator(settings)

    contracts = load_eval_contracts(eval_file)
    if max_queries is not None:
        contracts = contracts[:max_queries]

    print("=" * 80)
    print(f"DAY 3 FULL GENERATION BENCHMARK EVALUATION ({len(contracts)} Queries)")
    print("=" * 80)

    results: list[dict[str, Any]] = []

    # Counters
    total_queries = len(contracts)
    in_scope_count = 0
    oos_count = 0
    oos_refused_count = 0
    oos_false_answer_count = 0
    oos_low_confidence_count = 0

    total_claims = 0
    total_grounded_claims = 0
    total_invalid_refs = 0
    total_source_errors = 0
    total_supporting_only = 0

    total_citations = 0
    total_valid_citations = 0

    doc_aligned_in_scope = 0
    sec_aligned_in_scope = 0
    total_aligned_queries = 0
    total_rec_coverage_sum = 0.0
    rec_evaluated_queries = 0

    high_confidence_count = 0
    high_confidence_aligned_count = 0
    misaligned_high_confidence_count = 0
    confidence_downgrades = 0

    latencies: list[float] = []

    for idx, contract in enumerate(contracts, 1):
        q_id = contract.query_id
        q_text = contract.question
        lang = contract.language
        is_oos = contract.out_of_scope

        if is_oos:
            oos_count += 1
        else:
            in_scope_count += 1

        print(f"\n[{idx}/{total_queries}] Evaluating {q_id} ({lang}) [{'OOS' if is_oos else 'IN-SCOPE'}]:")
        print(f"  Query: {q_text}")

        t0 = time.perf_counter()

        # 1. Retrieval
        evidence_pack = retriever.retrieve_pack(q_text)
        retrieved_ids = [c.chunk_id for c in evidence_pack.evidence]

        # 2. Generation
        try:
            grounded_answer = generator.generate(evidence_pack)
        except Exception as gen_exc:
            logger.error("Generation failed on %s: %s", q_id, gen_exc)
            grounded_answer = GroundedAnswer(
                status=AnswerStatus.INSUFFICIENT_EVIDENCE,
                answer=f"Generation failed: {gen_exc}",
                claims=[],
                citations=[],
                confidence=Confidence(level=ConfidenceLevel.LOW, reason=str(gen_exc)),
                limitation="Evaluation exception caught.",
            )

        # 3. Grounding Diagnostics
        diagnostics = validate_generated_claims(
            grounded_answer.claims, evidence_pack, raise_on_error=False
        )

        # 4. Task Alignment Evaluation
        alignment = evaluate_task_alignment(
            grounded_answer, contract, evidence_pack
        )

        # 5. Confidence Calibration
        initial_conf_level = (
            grounded_answer.confidence.level
            if grounded_answer.confidence
            else None
        )
        calibrated_answer = calibrate_confidence_with_alignment(
            grounded_answer, alignment
        )
        calibrated_conf_level = (
            calibrated_answer.confidence.level
            if calibrated_answer.confidence
            else None
        )

        latency = time.perf_counter() - t0
        latencies.append(latency)

        # Check confidence calibration metrics
        if initial_conf_level != calibrated_conf_level:
            confidence_downgrades += 1

        if calibrated_conf_level == ConfidenceLevel.HIGH:
            high_confidence_count += 1
            if alignment.is_aligned:
                high_confidence_aligned_count += 1
            else:
                misaligned_high_confidence_count += 1

        # Check OOS metrics
        if is_oos:
            if alignment.out_of_scope_correctly_handled:
                oos_refused_count += 1
            else:
                oos_false_answer_count += 1
            if calibrated_conf_level == ConfidenceLevel.LOW:
                oos_low_confidence_count += 1
        else:
            if alignment.document_aligned:
                doc_aligned_in_scope += 1
            if alignment.section_aligned:
                sec_aligned_in_scope += 1

        if alignment.is_aligned:
            total_aligned_queries += 1

        if contract.expected_recommendations:
            total_rec_coverage_sum += alignment.recommendation_coverage_rate
            rec_evaluated_queries += 1

        # Accumulate structural claim / citation metrics
        total_claims += diagnostics.total_claims
        total_grounded_claims += diagnostics.grounded_claims
        total_invalid_refs += diagnostics.invalid_evidence_reference_count
        total_source_errors += diagnostics.source_attribution_errors
        total_supporting_only += diagnostics.supporting_only_claims

        valid_cits = [
            c for c in calibrated_answer.citations
            if c.evidence_id in evidence_pack.evidence_ids()
        ]
        total_citations += len(calibrated_answer.citations)
        total_valid_citations += len(valid_cits)

        print(f"  Status: {calibrated_answer.status.value} (Latency: {latency:.2f}s)")
        print(f"  Grounding: {'VALID' if diagnostics.is_valid else 'INVALID'} (Rate: {diagnostics.grounding_rate:.1%}, Claims: {diagnostics.grounded_claims}/{diagnostics.total_claims})")
        print(f"  Task Alignment: {'ALIGNED' if alignment.is_aligned else 'MISALIGNED'} (Doc: {alignment.document_aligned}, Sec: {alignment.section_aligned}, Rec Coverage: {alignment.recommendation_coverage_rate:.1%})")
        print(f"  Confidence: {calibrated_answer.confidence.to_dict() if calibrated_answer.confidence else None}")
        if alignment.alignment_errors:
            print(f"  Alignment Errors: {alignment.alignment_errors}")
        if alignment.alignment_warnings:
            print(f"  Alignment Warnings: {alignment.alignment_warnings}")

        eval_entry = {
            "query_id": q_id,
            "language": lang,
            "out_of_scope": is_oos,
            "question": q_text,
            "expected_document": contract.expected_document,
            "expected_section": contract.expected_section,
            "expected_recommendations": contract.expected_recommendations,
            "retrieved_evidence_ids": retrieved_ids,
            "status": calibrated_answer.status.value,
            "answer": calibrated_answer.answer,
            "claims": [c.to_dict() for c in calibrated_answer.claims],
            "citations": [c.to_dict() for c in calibrated_answer.citations],
            "confidence": (
                calibrated_answer.confidence.to_dict()
                if calibrated_answer.confidence
                else None
            ),
            "limitation": calibrated_answer.limitation,
            "latency_seconds": round(latency, 2),
            "diagnostics": diagnostics.to_dict(),
            "alignment": alignment.to_dict(),
        }
        results.append(eval_entry)

        # Rate-limiting guard between sequential LLM calls
        if idx < total_queries:
            time.sleep(4.5)

    # Summary Metrics
    grounding_rate = (
        total_grounded_claims / total_claims if total_claims > 0 else 1.0
    )
    citation_validity_rate = (
        total_valid_citations / total_citations if total_citations > 0 else 1.0
    )
    task_alignment_rate = (
        total_aligned_queries / total_queries if total_queries > 0 else 1.0
    )
    doc_alignment_rate = (
        doc_aligned_in_scope / in_scope_count if in_scope_count > 0 else 1.0
    )
    sec_alignment_rate = (
        sec_aligned_in_scope / in_scope_count if in_scope_count > 0 else 1.0
    )
    avg_rec_coverage = (
        total_rec_coverage_sum / rec_evaluated_queries
        if rec_evaluated_queries > 0
        else 1.0
    )
    oos_refusal_rate = (
        oos_refused_count / oos_count if oos_count > 0 else 1.0
    )
    oos_false_answer_rate = (
        oos_false_answer_count / oos_count if oos_count > 0 else 0.0
    )
    oos_low_conf_rate = (
        oos_low_confidence_count / oos_count if oos_count > 0 else 1.0
    )
    high_conf_precision = (
        high_confidence_aligned_count / high_confidence_count
        if high_confidence_count > 0
        else 1.0
    )
    avg_latency = (
        sum(latencies) / len(latencies) if latencies else 0.0
    )

    summary_metrics = {
        # Overview
        "total_queries_evaluated": total_queries,
        "in_scope_queries": in_scope_count,
        "out_of_scope_queries": oos_count,
        # Structural
        "total_claims": total_claims,
        "grounded_claims": total_grounded_claims,
        "grounding_rate": round(grounding_rate, 4),
        "total_citations": total_citations,
        "valid_citations": total_valid_citations,
        "citation_validity_rate": round(citation_validity_rate, 4),
        "invalid_evidence_reference_count": total_invalid_refs,
        "source_attribution_errors": total_source_errors,
        "supporting_only_claims_count": total_supporting_only,
        # Task Alignment
        "task_alignment_rate": round(task_alignment_rate, 4),
        "document_alignment_rate": round(doc_alignment_rate, 4),
        "section_alignment_rate": round(sec_alignment_rate, 4),
        "recommendation_coverage_rate": round(avg_rec_coverage, 4),
        # Safety & Out-of-Scope
        "out_of_scope_refusal_rate": round(oos_refusal_rate, 4),
        "false_answer_rate_for_OOS": round(oos_false_answer_rate, 4),
        "oos_low_confidence_rate": round(oos_low_conf_rate, 4),
        # Confidence Calibration
        "high_confidence_alignment_precision": round(high_conf_precision, 4),
        "misaligned_high_confidence_count": misaligned_high_confidence_count,
        "confidence_downgrade_count": confidence_downgrades,
        # Latency
        "average_latency_seconds": round(avg_latency, 2),
    }

    report = {
        "timestamp": "2026-08-19",
        "provider": settings.generation.provider,
        "model": settings.generation.model_name,
        "metrics": summary_metrics,
        "results": results,
    }

    output_file = Path("data/processed/generation_benchmark_results.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # Also update smoke results
    smoke_file = Path("data/processed/generation_smoke_results.json")
    with open(smoke_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 80)
    print("FULL BENCHMARK EVALUATION SUMMARY")
    print("=" * 80)
    for k, v in summary_metrics.items():
        print(f"  {k}: {v}")
    print(f"\nReport saved to: {output_file.resolve()}")

    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--max-queries",
        type=int,
        default=None,
        help="Limit number of evaluation queries to run.",
    )
    args = parser.parse_args()
    run_benchmark(max_queries=args.max_queries)


if __name__ == "__main__":
    main()
