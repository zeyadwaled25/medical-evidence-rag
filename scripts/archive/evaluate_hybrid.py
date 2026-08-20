from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.retrieval.hybrid_retriever import HybridRetriever

CHUNKS_PATH = Path("data/processed/chunk_optimization_v2/K_400_700_800_75/chunks.jsonl")
EVAL_PATH = Path("eval/retrieval_eval.json")

DENSE_TOP_K = 10
BM25_TOP_K = 10
RRF_CANDIDATE_K = 20
RRF_K = 60

AUDIT_CHUNK_IDS = {
    "Q06_AR": {
        "nice_ng136_1.4_c014",
    },
}


def load_eval(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("Evaluation file must contain a JSON array.")
    return data


def is_relevant(chunk: dict[str, Any], item: dict[str, Any]) -> bool:
    if item["out_of_scope"]:
        return False
    if chunk["document_id"] != item["expected_document"]:
        return False

    expected_recs = set(item.get("expected_recommendations", []))
    actual_recs = set(chunk.get("recommendation_ids", []))

    if chunk.get("content_type") == "recommendation" and expected_recs.intersection(
        actual_recs
    ):
        return True

    if not expected_recs and chunk.get("section_number") == item.get(
        "expected_section"
    ):
        return True

    return False


def is_section_evidence(
    chunk: dict[str, Any],
    item: dict[str, Any],
) -> bool:
    """Match the expected document and section, regardless of evidence type."""
    return (
        not item["out_of_scope"]
        and chunk.get("document_id") == item.get("expected_document")
        and chunk.get("section_number") == item.get("expected_section")
    )


def primary_evidence_ids(
    chunks: list[dict[str, Any]],
    item: dict[str, Any],
) -> set[str]:
    return {chunk["chunk_id"] for chunk in chunks if is_relevant(chunk, item)}


def candidate_target_ids(
    chunks: list[dict[str, Any]],
    item: dict[str, Any],
) -> set[str]:
    """
    Candidate-target IDs represent primary evidence only.

    Audit-only chunks must NEVER affect candidate recall.
    """
    explicit_ids = target_chunk_ids(item)

    if explicit_ids:
        primary_ids = primary_evidence_ids(chunks, item)

        invalid_ids = explicit_ids - primary_ids
        if invalid_ids:
            raise ValueError(
                f"Evaluation item {item.get('id')} declares "
                f"non-primary expected_chunk_ids: "
                f"{sorted(invalid_ids)}"
            )

        return explicit_ids

    return primary_evidence_ids(chunks, item)


def first_rank(
    rows: list[dict[str, Any]],
    predicate: Any,
) -> int | None:
    for rank, row in enumerate(rows, start=1):
        if predicate(row):
            return rank
    return None


def target_chunk_ids(item: dict[str, Any]) -> set[str]:
    return set(item.get("expected_chunk_ids", []))


def main() -> None:
    print("=" * 90)
    print("HYBRID RETRIEVAL — K PROVISIONAL CORPUS")
    print("=" * 90)
    print(f"Chunks : {CHUNKS_PATH}")
    print(f"Eval   : {EVAL_PATH}")

    evaluation = load_eval(EVAL_PATH)
    retriever = HybridRetriever(CHUNKS_PATH)

    primary_hits = {"dense": 0, "bm25": 0, "rrf": 0}
    section_hits = {"dense": 0, "bm25": 0, "rrf": 0}
    candidate_hits = {"dense": 0, "bm25": 0, "rrf": 0}
    failure_rows: list[dict[str, Any]] = []

    for item in evaluation:
        if item["out_of_scope"]:
            continue

        query = item["question"]
        dense = retriever.dense_search(query, top_k=DENSE_TOP_K)
        bm25 = retriever.bm25_search(query, top_k=BM25_TOP_K)
        hybrid = retriever.hybrid_search(
            query,
            dense_top_k=DENSE_TOP_K,
            bm25_top_k=BM25_TOP_K,
            candidate_top_k=RRF_CANDIDATE_K,
            rrf_k=RRF_K,
        )

        primary_ids = primary_evidence_ids(retriever.chunks, item)
        primary_target_ids = candidate_target_ids(retriever.chunks, item)
        rows_by_strategy = {
            "dense": dense,
            "bm25": bm25,
            "rrf": hybrid,
        }
        primary_ranks = {
            name: first_rank(rows, lambda row: is_relevant(row, item))
            for name, rows in rows_by_strategy.items()
        }
        section_ranks = {
            name: first_rank(rows, lambda row: is_section_evidence(row, item))
            for name, rows in rows_by_strategy.items()
        }
        primary_candidate_ranks = {
            name: first_rank(rows, lambda row: row["chunk_id"] in primary_target_ids)
            for name, rows in rows_by_strategy.items()
        }

        for name in rows_by_strategy:
            primary_hits[name] += int(primary_ranks[name] is not None)
            section_hits[name] += int(section_ranks[name] is not None)
            candidate_hits[name] += int(primary_candidate_ranks[name] is not None)

        if not all(
            primary_ranks[name] is not None for name in ("dense", "bm25", "rrf")
        ):
            failure_rows.append(
                {
                    "id": item.get("id"),
                    "language": item.get("language"),
                    "question": query,
                    "primary_evidence_ranks": primary_ranks,
                    "section_evidence_ranks": section_ranks,
                    "primary_candidate_ranks": primary_candidate_ranks,
                    "primary_evidence_ids": sorted(primary_ids),
                    "candidate_target_ids": sorted(primary_target_ids),
                    "dense_top": [c["chunk_id"] for c in dense[:5]],
                    "bm25_top": [c["chunk_id"] for c in bm25[:5]],
                    "rrf_top": [c["chunk_id"] for c in hybrid[:10]],
                }
            )

        if item.get("id") == "Q06_AR":
            print("\nQ06_AR diagnostic")
            print(f"  Primary evidence IDs: {sorted(primary_ids)}")
            print(f"  Candidate target IDs : {sorted(primary_target_ids)}")
            for label, name, rows in (
                ("DENSE", "dense", dense),
                ("BM25", "bm25", bm25),
                ("RRF", "rrf", hybrid),
            ):
                print(
                    f"  {label:6s} candidate: "
                    f"{primary_candidate_ranks[name] or 'MISS'} | "
                    f"primary: {primary_ranks[name] or 'MISS'} | "
                    f"section: {section_ranks[name] or 'MISS'}"
                )
                print(f"          top IDs: {[r['chunk_id'] for r in rows[:10]]}")

            audited_ids = AUDIT_CHUNK_IDS.get(item.get("id"), set())

            for audit_id in sorted(audited_ids):
                audited_chunk = next(
                    (
                        chunk
                        for chunk in retriever.chunks
                        if chunk["chunk_id"] == audit_id
                    ),
                    None,
                )

                if audited_chunk is None:
                    raise ValueError(
                        f"Audit chunk {audit_id} was not found."
                    )

                print(f"\n  Audited chunk: {audit_id}")

                for field in (
                    "section_number",
                    "section_title",
                    "recommendation_ids",
                    "content_type",
                    "page_numbers",
                ):
                    print(f"    {field}: {audited_chunk.get(field)}")

                print("    full_text:")
                print(audited_chunk["text"])

    total = sum(1 for item in evaluation if not item["out_of_scope"])
    print("\nEvaluation integrity results")
    for metric_name, values in (
        ("Primary recommendation evidence", primary_hits),
        ("Section-level evidence", section_hits),
        ("Candidate presence", candidate_hits),
    ):
        print(f"  {metric_name}:")
        print(
            f"    Dense @10 : {values['dense']}/{total} = {values['dense']/total:.4f}"
        )
        print(f"    BM25 @10  : {values['bm25']}/{total} = {values['bm25']/total:.4f}")
        print(f"    RRF @20   : {values['rrf']}/{total} = {values['rrf']/total:.4f}")

    print("\nGate interpretation:")
    if primary_hits["rrf"] < max(primary_hits["dense"], primary_hits["bm25"]):
        print("  ⚠ RRF candidate recall regressed.")
    else:
        print("  ✅ RRF candidate recall is not below the best individual retriever.")

    print("\nFailure rows:")
    for row in failure_rows:
        print(json.dumps(row, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
