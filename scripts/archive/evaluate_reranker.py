"""
Retrieval Evaluation V2.2 — Dense V1 vs Reranker V2.1 vs Metadata-Aware V2.2.

Compares:
    Dense (V1)             : BGE-M3 dense semantic retrieval
    Reranked (V2.1)        : BGE-M3 candidate retrieval + BAAI/bge-reranker-v2-m3
    Metadata-Aware (V2.2)  : Cross-Encoder + Clinical Recommendation Prior (boost=0.08)

Evaluation Criteria:
1. Evidence-level relevance: supporting != recommendation evidence.
2. Verified content_type metadata across all 34 corpus chunks.
3. Full metrics suite: P@3, P@5, Hit@3, Hit@5, MRR, Recall@5 for English, Arabic, and Overall.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from src.retrieval.retriever import DenseRetriever
from src.retrieval.reranker import (
    CrossEncoderReranker,
    MetadataAwareReranker,
    DEFAULT_RECOMMENDATION_BOOST,
)


# ============================================================
# PATHS & CONFIGURATION
# ============================================================

EVAL_PATH = Path("eval/retrieval_eval.json")
CHUNKS_PATH = Path("data/processed/chunks.jsonl")
OUTPUT_PATH = Path("data/processed/reranker_report.json")

CANDIDATE_K = 10
FINAL_TOP_K = 5

P3_WEIGHT = 0.60
P5_WEIGHT = 0.40

ENGLISH_WEIGHT = 0.50
ARABIC_WEIGHT = 0.50

RECOMMENDATION_BOOST = DEFAULT_RECOMMENDATION_BOOST

FAILURE_CASE_IDS = [
    "Q05_AR",
    "Q06_AR",
    "Q08_EN",
    "Q08_AR",
    "Q11_AR",
    "Q14_AR",
    "Q15_AR",
    "Q17_AR",
    "Q18_AR",
]


# ============================================================
# CORPUS & GROUND TRUTH
# ============================================================

def load_corpus() -> list[dict[str, Any]]:
    """
    Load all 34 chunks and verify content_type metadata.
    """
    chunks = []
    with CHUNKS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                chunks.append(json.loads(line))

    valid_types = {"recommendation", "supporting"}
    for c in chunks:
        c_type = c.get("content_type")
        if c_type not in valid_types:
            raise ValueError(
                f"Chunk {c.get('chunk_id')} has invalid content_type: {c_type}"
            )

    return chunks


def build_ground_truth_map(
    corpus: list[dict[str, Any]],
    evaluation: list[dict[str, Any]],
) -> dict[str, set[str]]:
    """
    Build ground truth relevant chunk IDs for each query.
    Evidence-level rule:
      Only 'recommendation' chunks matching expected_document and
      having overlap in recommendation_ids are valid evidence.
    """
    gt_map: dict[str, set[str]] = {}
    for item in evaluation:
        if item.get("out_of_scope", False):
            continue

        exp_doc = item["expected_document"]
        exp_recs = set(item.get("expected_recommendations", []))
        matching_chunks = set()

        for c in corpus:
            if (
                c.get("document_id") == exp_doc
                and c.get("content_type") == "recommendation"
                and bool(set(c.get("recommendation_ids", [])) & exp_recs)
            ):
                matching_chunks.add(c["chunk_id"])

        gt_map[item["id"]] = matching_chunks

    return gt_map


# ============================================================
# EVIDENCE-LEVEL RELEVANCE
# ============================================================

def is_relevant(
    chunk: dict[str, Any],
    item: dict[str, Any],
) -> bool:
    """
    Evidence-level relevance:
    supporting != recommendation evidence
    """
    if item.get("out_of_scope", False):
        return False

    if chunk.get("document_id") != item.get("expected_document"):
        return False

    if chunk.get("content_type") != "recommendation":
        return False

    expected_recs = set(item.get("expected_recommendations", []))
    retrieved_recs = set(chunk.get("recommendation_ids", []))

    return bool(expected_recs & retrieved_recs)


# ============================================================
# METRICS
# ============================================================

def precision_at_k(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    k: int,
) -> float:
    top_k = results[:k]
    if not top_k:
        return 0.0
    relevant = sum(is_relevant(r, item) for r in top_k)
    return relevant / len(top_k)


def hit_at_k(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    k: int,
) -> float:
    return float(any(is_relevant(r, item) for r in results[:k]))


def reciprocal_rank(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    max_k: int = 5,
) -> float:
    for rank, r in enumerate(results[:max_k], 1):
        if is_relevant(r, item):
            return 1.0 / rank
    return 0.0


def recall_at_k(
    results: list[dict[str, Any]],
    item: dict[str, Any],
    gt_map: dict[str, set[str]],
    k: int = 5,
) -> float:
    gt_set = gt_map.get(item["id"], set())
    if not gt_set:
        return 0.0
    ret_ids = {r["chunk_id"] for r in results[:k]}
    found = len(gt_set & ret_ids)
    return found / len(gt_set)


def mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


# ============================================================
# EVALUATION RUNNER
# ============================================================

def evaluate_strategy(
    name: str,
    results_per_query: list[tuple[dict[str, Any], list[dict[str, Any]]]],
    gt_map: dict[str, set[str]],
) -> dict[str, Any]:
    metrics: dict[str, dict[str, list[float]]] = {
        "en": {"p3": [], "p5": [], "hit3": [], "hit5": [], "mrr": [], "recall5": []},
        "ar": {"p3": [], "p5": [], "hit3": [], "hit5": [], "mrr": [], "recall5": []},
        "overall": {"p3": [], "p5": [], "hit3": [], "hit5": [], "mrr": [], "recall5": []},
    }

    per_query = []

    for item, results in results_per_query:
        is_oos = item.get("out_of_scope", False)
        lang = item["language"]

        if not is_oos:
            p3 = precision_at_k(results, item, 3)
            p5 = precision_at_k(results, item, 5)
            h3 = hit_at_k(results, item, 3)
            h5 = hit_at_k(results, item, 5)
            rr = reciprocal_rank(results, item, 5)
            rec5 = recall_at_k(results, item, gt_map, 5)

            first_rank = None
            for idx, r in enumerate(results[:5], 1):
                if is_relevant(r, item):
                    first_rank = idx
                    break

            metrics[lang]["p3"].append(p3)
            metrics[lang]["p5"].append(p5)
            metrics[lang]["hit3"].append(h3)
            metrics[lang]["hit5"].append(h5)
            metrics[lang]["mrr"].append(rr)
            metrics[lang]["recall5"].append(rec5)

            metrics["overall"]["p3"].append(p3)
            metrics["overall"]["p5"].append(p5)
            metrics["overall"]["hit3"].append(h3)
            metrics["overall"]["hit5"].append(h5)
            metrics["overall"]["mrr"].append(rr)
            metrics["overall"]["recall5"].append(rec5)
        else:
            p3 = p5 = h3 = h5 = rr = rec5 = None
            first_rank = None

        per_query.append({
            "id": item["id"],
            "pair_id": item.get("pair_id"),
            "language": lang,
            "out_of_scope": is_oos,
            "p_at_3": p3,
            "p_at_5": p5,
            "hit_at_3": h3,
            "hit_at_5": h5,
            "reciprocal_rank": rr,
            "recall_at_5": rec5,
            "first_relevant_rank": first_rank,
            "ground_truth_chunks": sorted(list(gt_map.get(item["id"], set()))),
            "top_5": [
                {
                    "rank": i + 1,
                    "chunk_id": r["chunk_id"],
                    "content_type": r.get("content_type"),
                    "section_number": r.get("section_number"),
                    "recommendation_ids": r.get("recommendation_ids", []),
                    "dense_score": r.get("dense_score", r.get("score")),
                    "reranker_score": r.get("reranker_score"),
                    "meta_boost": r.get("meta_boost"),
                    "final_ranking_score": r.get("final_ranking_score"),
                    "relevant": is_relevant(r, item) if not is_oos else None,
                }
                for i, r in enumerate(results[:5])
            ],
        })

    en_p3 = mean(metrics["en"]["p3"])
    en_p5 = mean(metrics["en"]["p5"])
    en_h3 = mean(metrics["en"]["hit3"])
    en_h5 = mean(metrics["en"]["hit5"])
    en_mrr = mean(metrics["en"]["mrr"])
    en_rec5 = mean(metrics["en"]["recall5"])
    en_score = P3_WEIGHT * en_p3 + P5_WEIGHT * en_p5

    ar_p3 = mean(metrics["ar"]["p3"])
    ar_p5 = mean(metrics["ar"]["p5"])
    ar_h3 = mean(metrics["ar"]["hit3"])
    ar_h5 = mean(metrics["ar"]["hit5"])
    ar_mrr = mean(metrics["ar"]["mrr"])
    ar_rec5 = mean(metrics["ar"]["recall5"])
    ar_score = P3_WEIGHT * ar_p3 + P5_WEIGHT * ar_p5

    ov_p3 = mean(metrics["overall"]["p3"])
    ov_p5 = mean(metrics["overall"]["p5"])
    ov_h3 = mean(metrics["overall"]["hit3"])
    ov_h5 = mean(metrics["overall"]["hit5"])
    ov_mrr = mean(metrics["overall"]["mrr"])
    ov_rec5 = mean(metrics["overall"]["recall5"])
    fs = ENGLISH_WEIGHT * en_score + ARABIC_WEIGHT * ar_score

    return {
        "strategy": name,
        "english": {
            "p_at_3": en_p3,
            "p_at_5": en_p5,
            "hit_at_3": en_h3,
            "hit_at_5": en_h5,
            "mrr": en_mrr,
            "recall_at_5": en_rec5,
            "score": en_score,
        },
        "arabic": {
            "p_at_3": ar_p3,
            "p_at_5": ar_p5,
            "hit_at_3": ar_h3,
            "hit_at_5": ar_h5,
            "mrr": ar_mrr,
            "recall_at_5": ar_rec5,
            "score": ar_score,
        },
        "overall": {
            "p_at_3": ov_p3,
            "p_at_5": ov_p5,
            "hit_at_3": ov_h3,
            "hit_at_5": ov_h5,
            "mrr": ov_mrr,
            "recall_at_5": ov_rec5,
            "final_score": fs,
        },
        "final_score": fs,
        "queries": per_query,
    }


# ============================================================
# MAIN
# ============================================================

def main() -> None:
    with EVAL_PATH.open("r", encoding="utf-8") as f:
        evaluation = json.load(f)

    corpus = load_corpus()
    gt_map = build_ground_truth_map(corpus, evaluation)

    print("=" * 105)
    print("RETRIEVAL EVALUATION V2.2 — Dense V1 vs Reranker V2.1 vs Metadata-Aware V2.2")
    print("=" * 105)
    print(f"Corpus chunks       : {len(corpus)} (verified content_types)")
    print(f"Total queries       : {len(evaluation)}")
    print(f"In-scope queries    : {len([q for q in evaluation if not q.get('out_of_scope')])}")
    print(f"Out-of-scope queries: {len([q for q in evaluation if q.get('out_of_scope')])}")
    print(f"Candidate K         : {CANDIDATE_K}")
    print(f"Final Top-K         : {FINAL_TOP_K}")
    print(f"Recommendation Boost: {RECOMMENDATION_BOOST}")

    # Stage 1: Dense Retrieval
    print("\n--- Running Stage 1: Dense Retrieval (BGE-M3) ---")
    retriever = DenseRetriever()
    dense_results = []
    candidates_by_query = []
    dense_latencies = []

    for item in evaluation:
        q = item["question"]
        t0 = time.perf_counter()
        top_dense = retriever.search(q, top_k=FINAL_TOP_K)
        ms = (time.perf_counter() - t0) * 1000.0
        dense_latencies.append(ms)
        dense_results.append((item, top_dense))

        cands = retriever.search(q, top_k=CANDIDATE_K)
        candidates_by_query.append((item, cands, ms))

    import gc
    del retriever
    gc.collect()

    # Stage 2: Cross-Encoder Inference
    print("\n--- Running Stage 2: Cross-Encoder Reranking ---")
    queries = [item["question"] for item, _, _ in candidates_by_query]
    candidate_lists = [cands for _, cands, _ in candidates_by_query]

    standard_reranker = CrossEncoderReranker(metadata_aware=False)
    t0 = time.perf_counter()
    batched_v2_1 = standard_reranker.rerank_batch(
        queries=queries,
        candidates_list=candidate_lists,
        top_k=FINAL_TOP_K,
        batch_size=32,
    )
    total_rerank_ms = (time.perf_counter() - t0) * 1000.0
    avg_rerank_ms = total_rerank_ms / len(queries)

    # Stage 3: Metadata-Aware Ranking
    meta_reranker = MetadataAwareReranker(
        recommendation_boost=RECOMMENDATION_BOOST
    )
    batched_v2_2 = meta_reranker.rerank_batch(
        queries=queries,
        candidates_list=candidate_lists,
        top_k=FINAL_TOP_K,
        batch_size=32,
    )

    reranked_v2_1_results = []
    reranked_v2_2_results = []
    reranked_latencies = []

    for (item, _, dense_ms), top_v2_1, top_v2_2 in zip(
        candidates_by_query, batched_v2_1, batched_v2_2
    ):
        total_ms = dense_ms + avg_rerank_ms
        reranked_latencies.append(total_ms)
        reranked_v2_1_results.append((item, top_v2_1))
        reranked_v2_2_results.append((item, top_v2_2))

    # Evaluate all 3 strategies
    dense_eval = evaluate_strategy("Dense (V1)", dense_results, gt_map)
    v2_1_eval = evaluate_strategy("Reranked (V2.1)", reranked_v2_1_results, gt_map)
    v2_2_eval = evaluate_strategy("Metadata-Aware (V2.2)", reranked_v2_2_results, gt_map)

    dense_eval["avg_latency_ms"] = mean(dense_latencies)
    v2_1_eval["avg_latency_ms"] = mean(reranked_latencies)
    v2_2_eval["avg_latency_ms"] = mean(reranked_latencies)

    # --------------------------------------------------------
    # Comparison Table
    # --------------------------------------------------------
    print("\n" + "=" * 105)
    print("RETRIEVAL EVALUATION COMPARISON TABLE (V1 vs V2.1 vs V2.2)")
    print("=" * 105)
    fmt_header = (
        f"{'Metric':<22} | {'Dense (V1)':>11} | {'Reranked (V2.1)':>15} | "
        f"{'Meta-Aware (V2.2)':>17} | {'Delta (V2.2 - V2.1)':>19} | {'Total Gain (V2.2 - V1)':>21}"
    )
    print(fmt_header)
    print("-" * 115)

    metrics_rows = [
        # English
        ("EN P@3", dense_eval["english"]["p_at_3"], v2_1_eval["english"]["p_at_3"], v2_2_eval["english"]["p_at_3"]),
        ("EN P@5", dense_eval["english"]["p_at_5"], v2_1_eval["english"]["p_at_5"], v2_2_eval["english"]["p_at_5"]),
        ("EN Hit@3", dense_eval["english"]["hit_at_3"], v2_1_eval["english"]["hit_at_3"], v2_2_eval["english"]["hit_at_3"]),
        ("EN Hit@5", dense_eval["english"]["hit_at_5"], v2_1_eval["english"]["hit_at_5"], v2_2_eval["english"]["hit_at_5"]),
        ("EN MRR", dense_eval["english"]["mrr"], v2_1_eval["english"]["mrr"], v2_2_eval["english"]["mrr"]),
        ("EN Recall@5", dense_eval["english"]["recall_at_5"], v2_1_eval["english"]["recall_at_5"], v2_2_eval["english"]["recall_at_5"]),
        ("EN Score", dense_eval["english"]["score"], v2_1_eval["english"]["score"], v2_2_eval["english"]["score"]),
        ("-" * 22, None, None, None),
        # Arabic
        ("AR P@3", dense_eval["arabic"]["p_at_3"], v2_1_eval["arabic"]["p_at_3"], v2_2_eval["arabic"]["p_at_3"]),
        ("AR P@5", dense_eval["arabic"]["p_at_5"], v2_1_eval["arabic"]["p_at_5"], v2_2_eval["arabic"]["p_at_5"]),
        ("AR Hit@3", dense_eval["arabic"]["hit_at_3"], v2_1_eval["arabic"]["hit_at_3"], v2_2_eval["arabic"]["hit_at_3"]),
        ("AR Hit@5", dense_eval["arabic"]["hit_at_5"], v2_1_eval["arabic"]["hit_at_5"], v2_2_eval["arabic"]["hit_at_5"]),
        ("AR MRR", dense_eval["arabic"]["mrr"], v2_1_eval["arabic"]["mrr"], v2_2_eval["arabic"]["mrr"]),
        ("AR Recall@5", dense_eval["arabic"]["recall_at_5"], v2_1_eval["arabic"]["recall_at_5"], v2_2_eval["arabic"]["recall_at_5"]),
        ("AR Score", dense_eval["arabic"]["score"], v2_1_eval["arabic"]["score"], v2_2_eval["arabic"]["score"]),
        ("-" * 22, None, None, None),
        # Overall
        ("Overall P@3", dense_eval["overall"]["p_at_3"], v2_1_eval["overall"]["p_at_3"], v2_2_eval["overall"]["p_at_3"]),
        ("Overall P@5", dense_eval["overall"]["p_at_5"], v2_1_eval["overall"]["p_at_5"], v2_2_eval["overall"]["p_at_5"]),
        ("Overall Hit@3", dense_eval["overall"]["hit_at_3"], v2_1_eval["overall"]["hit_at_3"], v2_2_eval["overall"]["hit_at_3"]),
        ("Overall Hit@5", dense_eval["overall"]["hit_at_5"], v2_1_eval["overall"]["hit_at_5"], v2_2_eval["overall"]["hit_at_5"]),
        ("Overall MRR", dense_eval["overall"]["mrr"], v2_1_eval["overall"]["mrr"], v2_2_eval["overall"]["mrr"]),
        ("Overall Recall@5", dense_eval["overall"]["recall_at_5"], v2_1_eval["overall"]["recall_at_5"], v2_2_eval["overall"]["recall_at_5"]),
        ("FINAL SCORE", dense_eval["final_score"], v2_1_eval["final_score"], v2_2_eval["final_score"]),
        ("Avg Latency (ms)", dense_eval["avg_latency_ms"], v2_1_eval["avg_latency_ms"], v2_2_eval["avg_latency_ms"]),
    ]

    for label, v1, v21, v22 in metrics_rows:
        if v1 is None:
            print("-" * 115)
            continue
        d_step = v22 - v21
        d_total = v22 - v1
        s_step = "+" if d_step >= 0 else ""
        s_total = "+" if d_total >= 0 else ""
        print(
            f"{label:<22} | {v1:>11.4f} | {v21:>15.4f} | "
            f"{v22:>17.4f} | {s_step}{d_step:>18.4f} | {s_total}{d_total:>20.4f}"
        )

    # --------------------------------------------------------
    # Failure Cases & Key Queries Analysis
    # --------------------------------------------------------
    print("\n" + "=" * 105)
    print("KEY QUERY & RANK SHIFT ANALYSIS")
    print("=" * 105)

    dense_by_id = {item["id"]: results for item, results in dense_results}
    v21_by_id = {item["id"]: results for item, results in reranked_v2_1_results}
    v22_by_id = {item["id"]: results for item, results in reranked_v2_2_results}
    eval_by_id = {item["id"]: item for item in evaluation}

    for qid in FAILURE_CASE_IDS:
        item = eval_by_id.get(qid)
        if not item:
            continue
        d_top = dense_by_id.get(qid, [])
        v21_top = v21_by_id.get(qid, [])
        v22_top = v22_by_id.get(qid, [])
        gt = gt_map.get(qid, set())

        d_rr = reciprocal_rank(d_top, item, 5)
        v21_rr = reciprocal_rank(v21_top, item, 5)
        v22_rr = reciprocal_rank(v22_top, item, 5)

        status = (
            "RESOLVED IN V2.2"
            if v22_rr > v21_rr
            else "IMPROVED IN V2"
            if v22_rr > d_rr
            else "STILL FAILING"
            if v22_rr == 0.0
            else "UNCHANGED"
        )

        print(f"\n--- {qid} [{status}] ---")
        print(f"Query: {item['question']}")
        print(f"Ground Truth Chunks: {sorted(list(gt))}")
        print(f"MRR -> Dense V1: {d_rr:.4f} | Reranked V2.1: {v21_rr:.4f} | Meta-Aware V2.2: {v22_rr:.4f}")
        print("  Top-3 chunks in V2.2:")
        for idx, r in enumerate(v22_top[:3], 1):
            rel = is_relevant(r, item)
            mark = "Y" if rel else "N"
            print(
                f"    {idx}. [{mark}] {r['chunk_id']:<30} "
                f"type={r.get('content_type'):<14} "
                f"rerank={r.get('reranker_score', 0):.4f} "
                f"boost={r.get('meta_boost', 0):.2f} "
                f"final={r.get('final_ranking_score', 0):.4f}"
            )

    # --------------------------------------------------------
    # Save Report
    # --------------------------------------------------------
    report = {
        "version": "2.2",
        "evaluation_type": "evidence_level",
        "description": "Comparative evaluation of Dense V1, Reranker V2.1, and Metadata-Aware V2.2 under evidence-level relevance.",
        "config": {
            "candidate_k": CANDIDATE_K,
            "final_top_k": FINAL_TOP_K,
            "p3_weight": P3_WEIGHT,
            "p5_weight": P5_WEIGHT,
            "en_weight": ENGLISH_WEIGHT,
            "ar_weight": ARABIC_WEIGHT,
            "recommendation_boost": RECOMMENDATION_BOOST,
        },
        "dense_v1": dense_eval,
        "reranked_v2_1": v2_1_eval,
        "metadata_aware_v2_2": v2_2_eval,
        "delta_v2_2_vs_v2_1": {
            "overall_final_score": v2_2_eval["final_score"] - v2_1_eval["final_score"],
            "overall_p_at_3": v2_2_eval["overall"]["p_at_3"] - v2_1_eval["overall"]["p_at_3"],
            "overall_p_at_5": v2_2_eval["overall"]["p_at_5"] - v2_1_eval["overall"]["p_at_5"],
            "overall_hit_at_3": v2_2_eval["overall"]["hit_at_3"] - v2_1_eval["overall"]["hit_at_3"],
            "overall_hit_at_5": v2_2_eval["overall"]["hit_at_5"] - v2_1_eval["overall"]["hit_at_5"],
            "overall_mrr": v2_2_eval["overall"]["mrr"] - v2_1_eval["overall"]["mrr"],
            "overall_recall_at_5": v2_2_eval["overall"]["recall_at_5"] - v2_1_eval["overall"]["recall_at_5"],
            "en_mrr": v2_2_eval["english"]["mrr"] - v2_1_eval["english"]["mrr"],
            "ar_mrr": v2_2_eval["arabic"]["mrr"] - v2_1_eval["arabic"]["mrr"],
        },
        "total_gain_v2_2_vs_v1": {
            "overall_final_score": v2_2_eval["final_score"] - dense_eval["final_score"],
            "overall_p_at_3": v2_2_eval["overall"]["p_at_3"] - dense_eval["overall"]["p_at_3"],
            "overall_p_at_5": v2_2_eval["overall"]["p_at_5"] - dense_eval["overall"]["p_at_5"],
            "overall_hit_at_3": v2_2_eval["overall"]["hit_at_3"] - dense_eval["overall"]["hit_at_3"],
            "overall_hit_at_5": v2_2_eval["overall"]["hit_at_5"] - dense_eval["overall"]["hit_at_5"],
            "overall_mrr": v2_2_eval["overall"]["mrr"] - dense_eval["overall"]["mrr"],
            "overall_recall_at_5": v2_2_eval["overall"]["recall_at_5"] - dense_eval["overall"]["recall_at_5"],
            "en_mrr": v2_2_eval["english"]["mrr"] - dense_eval["english"]["mrr"],
            "ar_mrr": v2_2_eval["arabic"]["mrr"] - dense_eval["arabic"]["mrr"],
        },
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\nReport saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
