"""
BM25 V1 Forensic Diagnostic — K Corpus.

Runs all 36 in-scope queries through BM25 V1 and produces a detailed
diagnostic report to identify WHY BM25 prefers special/supporting chunks
and fails on Arabic queries.

Outputs:
  - Console: per-query diagnostics, Q06_AR forensic block, IDF analysis
  - JSON: data/processed/bm25_v1_diagnostic.json
"""

from __future__ import annotations

import io
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Fix Windows console encoding for Arabic output
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )

from src.retrieval.bm25 import BM25Retriever, tokenize, normalize_text

# ============================================================
# PATHS & CONFIGURATION
# ============================================================

CHUNKS_PATH = Path(
    "data/processed/chunk_optimization_v2/K_400_700_800_75/chunks.jsonl"
)
EVAL_PATH = Path("eval/retrieval_eval.json")
OUTPUT_PATH = Path("data/processed/bm25_v1_diagnostic.json")

BM25_TOP_K = 10

# Q06_AR primary evidence target
Q06_AR_TARGET = "nice_ng136_1.4_c013"

# ============================================================
# DATA LOADING
# ============================================================


def load_chunks(path: Path) -> list[dict[str, Any]]:
    """Load K corpus chunks."""
    chunks: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def load_eval(path: Path) -> list[dict[str, Any]]:
    """Load evaluation queries."""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data


# ============================================================
# RELEVANCE (same contract as evaluate_hybrid.py)
# ============================================================


def is_primary_evidence(
    chunk: dict[str, Any], item: dict[str, Any]
) -> bool:
    """Primary recommendation evidence relevance."""
    if item.get("out_of_scope", False):
        return False
    if chunk.get("document_id") != item.get("expected_document"):
        return False
    expected_recs = set(item.get("expected_recommendations", []))
    actual_recs = set(chunk.get("recommendation_ids", []))
    if (
        chunk.get("content_type") == "recommendation"
        and expected_recs & actual_recs
    ):
        return True
    if not expected_recs and chunk.get("section_number") == item.get(
        "expected_section"
    ):
        return True
    return False


def find_primary_target_ids(
    chunks: list[dict[str, Any]], item: dict[str, Any]
) -> list[str]:
    """Find all chunk IDs that are primary evidence for this query."""
    return [
        c["chunk_id"]
        for c in chunks
        if is_primary_evidence(c, item)
    ]


# ============================================================
# TOKEN ANALYSIS HELPERS
# ============================================================


def token_overlap(
    tokens_a: list[str], tokens_b: list[str]
) -> dict[str, Any]:
    """Compute token overlap statistics."""
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    common = set_a & set_b
    return {
        "query_tokens": len(set_a),
        "doc_tokens": len(set_b),
        "overlap_count": len(common),
        "overlap_ratio_query": (
            len(common) / len(set_a) if set_a else 0.0
        ),
        "overlap_ratio_doc": (
            len(common) / len(set_b) if set_b else 0.0
        ),
        "overlap_terms": sorted(common),
    }


# ============================================================
# MAIN DIAGNOSTIC
# ============================================================


def run_diagnostic() -> dict[str, Any]:
    """Run full BM25 V1 forensic diagnostic."""
    print("=" * 90)
    print("BM25 V1 FORENSIC DIAGNOSTIC — K CORPUS")
    print("=" * 90)

    chunks = load_chunks(CHUNKS_PATH)
    evaluation = load_eval(EVAL_PATH)
    in_scope = [q for q in evaluation if not q.get("out_of_scope", False)]

    print(f"Corpus chunks  : {len(chunks)}")
    print(f"Total queries  : {len(evaluation)}")
    print(f"In-scope       : {len(in_scope)}")

    # Build BM25 retriever
    bm25 = BM25Retriever(chunks)

    # --------------------------------------------------------
    # IDF Analysis: which terms have highest/lowest IDF?
    # --------------------------------------------------------
    sorted_idf = sorted(
        bm25.idf.items(), key=lambda x: x[1], reverse=True
    )
    high_idf = sorted_idf[:30]
    low_idf = sorted_idf[-30:]

    print("\n--- TOP 30 HIGHEST IDF TERMS (most discriminating) ---")
    for term, idf_val in high_idf:
        df = bm25.document_frequency[term]
        print(f"  {term:30s}  IDF={idf_val:.4f}  DF={df}/{bm25.n_docs}")

    print("\n--- TOP 30 LOWEST IDF TERMS (least discriminating) ---")
    for term, idf_val in low_idf:
        df = bm25.document_frequency[term]
        print(f"  {term:30s}  IDF={idf_val:.4f}  DF={df}/{bm25.n_docs}")

    # --------------------------------------------------------
    # Corpus document length analysis
    # --------------------------------------------------------
    print("\n--- CORPUS DOCUMENT LENGTH ANALYSIS ---")
    print(f"  Average document length: {bm25.avgdl:.1f} tokens")
    for i, chunk in enumerate(chunks):
        dl = bm25.doc_lengths[i]
        ratio = dl / bm25.avgdl
        content_type = chunk.get("content_type", "?")
        print(
            f"  {chunk['chunk_id']:40s} "
            f"len={dl:5d}  ratio={ratio:.2f}  "
            f"type={content_type}"
        )

    # --------------------------------------------------------
    # Special chunk analysis: what makes them BM25-attractive?
    # --------------------------------------------------------
    special_indices = [
        i
        for i, c in enumerate(chunks)
        if "special" in c["chunk_id"]
        and c["document_id"] == "nice_ng136"
    ]
    special_token_sets = [
        set(bm25.tokenized_corpus[i]) for i in special_indices
    ]

    # Find terms that appear in ALL special chunks
    if special_token_sets:
        common_special_terms = set.intersection(*special_token_sets)
        print(
            f"\n--- TERMS COMMON TO ALL {len(special_indices)} "
            f"NICE SPECIAL CHUNKS ---"
        )
        # Sort by IDF (lowest first = most common in corpus)
        common_sorted = sorted(
            common_special_terms,
            key=lambda t: bm25.idf.get(t, 0),
        )
        for term in common_sorted[:40]:
            idf_val = bm25.idf.get(term, 0)
            df = bm25.document_frequency.get(term, 0)
            print(
                f"  {term:30s}  IDF={idf_val:.4f}  "
                f"DF={df}/{bm25.n_docs}"
            )

    # --------------------------------------------------------
    # Per-query BM25 diagnostic
    # --------------------------------------------------------
    print("\n" + "=" * 90)
    print("PER-QUERY BM25 DIAGNOSTIC")
    print("=" * 90)

    query_diagnostics: list[dict[str, Any]] = []
    primary_hit_en = 0
    primary_hit_ar = 0
    total_en = 0
    total_ar = 0

    for item in in_scope:
        qid = item["id"]
        lang = item["language"]
        query = item["question"]
        query_tokens = tokenize(query)

        primary_ids = find_primary_target_ids(chunks, item)
        bm25_results = bm25.search(query, top_k=BM25_TOP_K)

        # Find primary target rank and score
        target_rank = None
        target_score = None
        for r in bm25_results:
            if r["chunk_id"] in primary_ids:
                target_rank = r["rank"]
                target_score = r["bm25_score"]
                break

        # Also check full corpus for target rank
        full_target_rank = None
        full_target_score = None
        for idx, chunk in enumerate(chunks):
            if chunk["chunk_id"] in primary_ids:
                score = bm25.score(query, idx)
                if full_target_rank is None or score > full_target_score:
                    full_target_score = score
                    # Need to find actual rank
                    pass

        # Compute all scores to find true rank
        all_scores = [
            (idx, bm25.score(query, idx))
            for idx in range(len(chunks))
        ]
        all_scores.sort(key=lambda x: (-x[1], x[0]))

        # Find best primary target in full ranking
        best_primary_rank = None
        best_primary_score = None
        best_primary_id = None
        for rank_pos, (idx, score) in enumerate(all_scores, start=1):
            if chunks[idx]["chunk_id"] in primary_ids:
                best_primary_rank = rank_pos
                best_primary_score = score
                best_primary_id = chunks[idx]["chunk_id"]
                break

        # Count special chunks in top 10
        special_in_top10 = sum(
            1
            for r in bm25_results
            if "special" in r["chunk_id"]
            and r["document_id"] == "nice_ng136"
        )

        # Token overlaps
        top_results_detail = []
        for r in bm25_results:
            r_idx = next(
                i
                for i, c in enumerate(chunks)
                if c["chunk_id"] == r["chunk_id"]
            )
            doc_tokens = bm25.tokenized_corpus[r_idx]
            overlap = token_overlap(query_tokens, doc_tokens)
            top_results_detail.append(
                {
                    "rank": r["rank"],
                    "chunk_id": r["chunk_id"],
                    "bm25_score": round(r["bm25_score"], 4),
                    "document_id": r.get("document_id"),
                    "section_number": r.get("section_number"),
                    "content_type": r.get("content_type"),
                    "recommendation_ids": r.get(
                        "recommendation_ids", []
                    ),
                    "token_overlap_count": overlap["overlap_count"],
                    "overlap_terms": overlap["overlap_terms"],
                }
            )

        is_hit = target_rank is not None
        if lang == "en":
            total_en += 1
            if is_hit:
                primary_hit_en += 1
        else:
            total_ar += 1
            if is_hit:
                primary_hit_ar += 1

        diag = {
            "query_id": qid,
            "language": lang,
            "query": query,
            "normalized_query_tokens": query_tokens,
            "primary_target_ids": primary_ids,
            "bm25_target_rank_in_top10": target_rank,
            "bm25_target_score_in_top10": (
                round(target_score, 4)
                if target_score is not None
                else None
            ),
            "bm25_full_rank": best_primary_rank,
            "bm25_full_score": (
                round(best_primary_score, 4)
                if best_primary_score is not None
                else None
            ),
            "bm25_full_best_id": best_primary_id,
            "special_chunks_in_top10": special_in_top10,
            "top_10": top_results_detail,
        }
        query_diagnostics.append(diag)

        # Console output
        status = "HIT" if is_hit else "MISS"
        print(
            f"\n  {qid:10s} [{lang}] {status:4s}  "
            f"target_rank={target_rank or '—':>4}  "
            f"full_rank={best_primary_rank or '—':>4}  "
            f"special_in_top10={special_in_top10}  "
            f"targets={primary_ids}"
        )
        print(f"    Query: {query[:80]}...")
        print(f"    Query tokens: {query_tokens[:15]}...")
        for rd in top_results_detail[:5]:
            marker = "★" if rd["chunk_id"] in primary_ids else " "
            print(
                f"    {marker} #{rd['rank']:2d}  "
                f"score={rd['bm25_score']:.4f}  "
                f"{rd['chunk_id']:40s}  "
                f"type={rd['content_type']:14s}  "
                f"overlap={rd['token_overlap_count']}"
            )

    # --------------------------------------------------------
    # Q06_AR FORENSIC BLOCK
    # --------------------------------------------------------
    print("\n" + "=" * 90)
    print("Q06_AR DETAILED FORENSIC BLOCK")
    print("=" * 90)

    q06_diag = next(
        d for d in query_diagnostics if d["query_id"] == "Q06_AR"
    )
    q06_item = next(
        q for q in in_scope if q["id"] == "Q06_AR"
    )

    print(f"  Query: {q06_diag['query']}")
    print(f"  Primary target: {Q06_AR_TARGET}")
    print(f"  All primary IDs: {q06_diag['primary_target_ids']}")
    print(
        f"  BM25 rank in top-10: "
        f"{q06_diag['bm25_target_rank_in_top10'] or 'MISS'}"
    )
    print(
        f"  BM25 full corpus rank: "
        f"{q06_diag['bm25_full_rank'] or 'MISS'}"
    )
    print(
        f"  BM25 full corpus score: "
        f"{q06_diag['bm25_full_score']}"
    )
    print(
        f"  Normalized query tokens: "
        f"{q06_diag['normalized_query_tokens']}"
    )

    # Find c013 index and compute detailed score breakdown
    c013_idx = next(
        i
        for i, c in enumerate(chunks)
        if c["chunk_id"] == Q06_AR_TARGET
    )
    c013_tokens = bm25.tokenized_corpus[c013_idx]
    c013_freq = Counter(c013_tokens)
    q06_query_tokens = tokenize(q06_item["question"])

    print(f"\n  c013 token count: {len(c013_tokens)}")
    print(f"  c013 unique tokens: {len(set(c013_tokens))}")

    overlap_c013 = token_overlap(q06_query_tokens, c013_tokens)
    print(f"  Token overlap with query: {overlap_c013['overlap_count']}")
    print(f"  Overlap terms: {overlap_c013['overlap_terms']}")

    # Per-term score contribution for c013
    print("\n  Per-term BM25 score breakdown for c013:")
    dl_c013 = bm25.doc_lengths[c013_idx]
    norm_c013 = 1.0 - bm25.b + bm25.b * (dl_c013 / bm25.avgdl)
    total_c013_score = 0.0
    for term in q06_query_tokens:
        tf = c013_freq.get(term, 0)
        idf_val = bm25.idf.get(term, 0.0)
        if tf > 0:
            contrib = idf_val * (
                (tf * (bm25.k1 + 1.0)) / (tf + bm25.k1 * norm_c013)
            )
        else:
            contrib = 0.0
        total_c013_score += contrib
        df = bm25.document_frequency.get(term, 0)
        print(
            f"    {term:25s}  tf={tf:3d}  "
            f"IDF={idf_val:.4f}  DF={df:2d}/{bm25.n_docs}  "
            f"contrib={contrib:.4f}"
        )
    print(f"  Total BM25 score for c013: {total_c013_score:.4f}")

    # Compare with top BM25 result for Q06_AR
    print("\n  Top 10 BM25 results for Q06_AR:")
    for rd in q06_diag["top_10"]:
        marker = "★" if rd["chunk_id"] in q06_diag["primary_target_ids"] else " "
        print(
            f"    {marker} #{rd['rank']:2d}  "
            f"score={rd['bm25_score']:.4f}  "
            f"{rd['chunk_id']:40s}  "
            f"type={rd['content_type']:14s}  "
            f"sec={rd['section_number']}  "
            f"recs={rd['recommendation_ids'][:5]}  "
            f"overlap={rd['token_overlap_count']}"
        )

    # Score breakdown for top-1 result to compare
    top1_id = q06_diag["top_10"][0]["chunk_id"]
    top1_idx = next(
        i for i, c in enumerate(chunks) if c["chunk_id"] == top1_id
    )
    top1_tokens = bm25.tokenized_corpus[top1_idx]
    top1_freq = Counter(top1_tokens)
    dl_top1 = bm25.doc_lengths[top1_idx]
    norm_top1 = 1.0 - bm25.b + bm25.b * (dl_top1 / bm25.avgdl)

    print(f"\n  Score breakdown for top-1 ({top1_id}):")
    for term in q06_query_tokens:
        tf = top1_freq.get(term, 0)
        idf_val = bm25.idf.get(term, 0.0)
        if tf > 0:
            contrib = idf_val * (
                (tf * (bm25.k1 + 1.0)) / (tf + bm25.k1 * norm_top1)
            )
        else:
            contrib = 0.0
        df = bm25.document_frequency.get(term, 0)
        print(
            f"    {term:25s}  tf={tf:3d}  "
            f"IDF={idf_val:.4f}  DF={df:2d}/{bm25.n_docs}  "
            f"contrib={contrib:.4f}"
        )

    # --------------------------------------------------------
    # AGGREGATE ANALYSIS
    # --------------------------------------------------------
    print("\n" + "=" * 90)
    print("AGGREGATE BM25 V1 ANALYSIS")
    print("=" * 90)

    total_queries = len(in_scope)
    total_hits = primary_hit_en + primary_hit_ar
    print(f"  Primary Recall@{BM25_TOP_K}:")
    print(
        f"    Overall: {total_hits}/{total_queries} "
        f"= {total_hits / total_queries:.4f}"
    )
    print(
        f"    English: {primary_hit_en}/{total_en} "
        f"= {primary_hit_en / total_en:.4f}"
    )
    print(
        f"    Arabic : {primary_hit_ar}/{total_ar} "
        f"= {primary_hit_ar / total_ar:.4f}"
    )

    # Content type distribution in top-10 across all queries
    type_counts: Counter[str] = Counter()
    special_by_query: dict[str, int] = {}
    for diag in query_diagnostics:
        for rd in diag["top_10"]:
            ctype = rd.get("content_type", "unknown")
            type_counts[ctype] += 1
        special_by_query[diag["query_id"]] = diag[
            "special_chunks_in_top10"
        ]

    print(f"\n  Content type distribution in BM25 top-{BM25_TOP_K}:")
    for ctype, count in type_counts.most_common():
        print(f"    {ctype:20s}: {count}")

    avg_special = sum(special_by_query.values()) / len(
        special_by_query
    )
    print(
        f"\n  Average NICE special chunks in top-10: {avg_special:.2f}"
    )
    print("  Queries with most special chunk pollution:")
    worst_special = sorted(
        special_by_query.items(), key=lambda x: -x[1]
    )[:10]
    for qid, count in worst_special:
        print(f"    {qid}: {count}")

    # Miss analysis
    misses = [
        d
        for d in query_diagnostics
        if d["bm25_target_rank_in_top10"] is None
    ]
    print(f"\n  Total BM25 @{BM25_TOP_K} misses: {len(misses)}")
    for m in misses:
        print(
            f"    {m['query_id']:10s} [{m['language']}]  "
            f"full_rank={m['bm25_full_rank'] or '—'}  "
            f"targets={m['primary_target_ids']}"
        )

    # --------------------------------------------------------
    # BUILD REPORT
    # --------------------------------------------------------
    report = {
        "version": "bm25_v1_diagnostic",
        "corpus": str(CHUNKS_PATH),
        "chunk_count": len(chunks),
        "query_count": total_queries,
        "bm25_config": {
            "k1": bm25.k1,
            "b": bm25.b,
            "avgdl": round(bm25.avgdl, 2),
            "top_k": BM25_TOP_K,
        },
        "aggregate": {
            "primary_recall_at_10": round(
                total_hits / total_queries, 4
            ),
            "en_recall_at_10": round(
                primary_hit_en / total_en, 4
            ),
            "ar_recall_at_10": round(
                primary_hit_ar / total_ar, 4
            ),
            "total_misses": len(misses),
            "avg_special_in_top10": round(avg_special, 2),
        },
        "miss_ids": [m["query_id"] for m in misses],
        "content_type_distribution_top10": dict(
            type_counts.most_common()
        ),
        "q06_ar": {
            "primary_target": Q06_AR_TARGET,
            "bm25_rank_in_top10": q06_diag[
                "bm25_target_rank_in_top10"
            ],
            "bm25_full_rank": q06_diag["bm25_full_rank"],
            "bm25_full_score": q06_diag["bm25_full_score"],
            "token_overlap": overlap_c013,
        },
        "queries": query_diagnostics,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n  Report saved to: {OUTPUT_PATH}")
    return report


def main() -> None:
    run_diagnostic()


if __name__ == "__main__":
    main()
