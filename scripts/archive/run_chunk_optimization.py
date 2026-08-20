from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

from src.ingestion.chunker import (
    ChunkingConfig,
    build_content_units,
    group_segments_by_section,
    pack_units_into_chunks,
    remove_heading_only_units,
)

SECTIONS_PATH = Path("data/processed/section_segments.jsonl")

BASELINE_CHUNKS_PATH = Path("data/processed/chunks.jsonl")

EVAL_PATH = Path("eval/retrieval_eval.json")

OUTPUT_ROOT = Path("data/processed/chunk_optimization_v2")

REPORT_PATH = Path("data/processed/chunk_optimization_report_v2.json")

MODEL_NAME = "BAAI/bge-m3"


CONFIGS = {
    # No overlap
    "A_400_500_800_0": ChunkingConfig(
        min_tokens=400,
        target_tokens=500,
        max_tokens=800,
        overlap_tokens=0,
    ),
    "B_400_600_800_0": ChunkingConfig(
        min_tokens=400,
        target_tokens=600,
        max_tokens=800,
        overlap_tokens=0,
    ),
    "C_400_700_800_0": ChunkingConfig(
        min_tokens=400,
        target_tokens=700,
        max_tokens=800,
        overlap_tokens=0,
    ),
    # 50-token logical overlap
    "D_400_500_800_50": ChunkingConfig(
        min_tokens=400,
        target_tokens=500,
        max_tokens=800,
        overlap_tokens=50,
    ),
    "E_400_600_800_50": ChunkingConfig(
        min_tokens=400,
        target_tokens=600,
        max_tokens=800,
        overlap_tokens=50,
    ),
    "F_400_700_800_50": ChunkingConfig(
        min_tokens=400,
        target_tokens=700,
        max_tokens=800,
        overlap_tokens=50,
    ),
    # 100-token logical overlap
    "G_400_500_800_100": ChunkingConfig(
        min_tokens=400,
        target_tokens=500,
        max_tokens=800,
        overlap_tokens=100,
    ),
    "H_400_600_800_100": ChunkingConfig(
        min_tokens=400,
        target_tokens=600,
        max_tokens=800,
        overlap_tokens=100,
    ),
    "I_400_700_800_100": ChunkingConfig(
        min_tokens=400,
        target_tokens=700,
        max_tokens=800,
        overlap_tokens=100,
    ),
    # Confirmation overlaps for configuration C
    "J_400_700_800_25": ChunkingConfig(
        min_tokens=400,
        target_tokens=700,
        max_tokens=800,
        overlap_tokens=25,
    ),
    "K_400_700_800_75": ChunkingConfig(
        min_tokens=400,
        target_tokens=700,
        max_tokens=800,
        overlap_tokens=75,
    ),
}


def load_jsonl(
    path: Path,
) -> list[dict[str, Any]]:

    records = []

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            if line.strip():
                records.append(json.loads(line))

    return records


def load_eval() -> list[dict[str, Any]]:

    with EVAL_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("retrieval_eval.json must contain a JSON array.")

    return data


def document_metadata_from_existing_chunks(
    chunks: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:

    metadata = {}

    for chunk in chunks:

        document_id = chunk["document_id"]

        if document_id not in metadata:

            metadata[document_id] = {
                "document_name": chunk.get("document_name"),
                "organization": chunk.get("organization"),
                "source_url": chunk.get("source_url"),
            }

    return metadata


def build_candidate_chunks(
    segments: list[dict[str, Any]],
    config: ChunkingConfig,
) -> list[dict[str, Any]]:

    grouped_by_document: dict[
        str,
        list[dict[str, Any]],
    ] = {}

    for segment in segments:

        document_id = segment["document_id"]

        grouped_by_document.setdefault(
            document_id,
            [],
        ).append(segment)

    all_chunks: list[dict[str, Any]] = []

    for document_id, document_segments in grouped_by_document.items():

        grouped_sections = group_segments_by_section(document_segments)

        chunk_index = 1

        for section_key in sorted(
            grouped_sections.keys(),
            key=lambda key: (
                key[0] or "",
                key[1],
            ),
        ):

            section_segments = grouped_sections[section_key]

            units = build_content_units(section_segments)

            # Structural headings are hierarchy metadata, not evidence.
            # Remove tiny heading-only units before packing so they cannot
            # become standalone retrieval chunks.
            units = remove_heading_only_units(units)

            if not units:
                continue

            chunks = pack_units_into_chunks(
                units,
                document_id=document_id,
                config=config,
                starting_index=chunk_index,
            )

            chunk_index += len(chunks)

            for chunk in chunks:

                record = {
                    "chunk_id": (
                        f"{document_id}_"
                        f"{chunk.section_number or 'special'}_"
                        f"c{chunk.chunk_index:03d}"
                    ),
                    "document_id": (chunk.document_id),
                    "section_number": (chunk.section_number),
                    "section_title": (chunk.section_title),
                    "text": chunk.text,
                    "page_number": (chunk.page_numbers[0]),
                    "page_numbers": (chunk.page_numbers),
                    "recommendation_ids": (chunk.recommendation_ids),
                    "token_count_estimate": (chunk.token_count),
                    "chunk_index": (chunk.chunk_index),
                    "split_recommendation": (chunk.split_recommendation),
                    "content_type": (chunk.content_type),
                }

                all_chunks.append(record)

    return all_chunks


def add_document_metadata(
    chunks: list[dict[str, Any]],
    document_metadata: dict[str, dict[str, Any]],
) -> None:

    for chunk in chunks:

        metadata = document_metadata[chunk["document_id"]]

        chunk["document_name"] = metadata["document_name"]

        chunk["organization"] = metadata["organization"]

        chunk["source_url"] = metadata["source_url"]


def is_relevant(
    chunk: dict[str, Any],
    item: dict[str, Any],
) -> bool:

    if item["out_of_scope"]:
        return False

    if chunk["document_id"] != item["expected_document"]:
        return False

    expected_recommendations = set(
        item.get(
            "expected_recommendations",
            [],
        )
    )

    actual_recommendations = set(
        chunk.get(
            "recommendation_ids",
            [],
        )
    )

    # Evidence-level relevance:
    # recommendation chunk + matching expected recommendation.
    if chunk.get("content_type") == "recommendation" and (
        expected_recommendations & actual_recommendations
    ):
        return True

    # Fallback for questions without explicit
    # recommendation targets.
    if not expected_recommendations and chunk.get("section_number") == item.get(
        "expected_section"
    ):
        return True

    return False


def evaluate(
    chunks: list[dict[str, Any]],
    evaluation_set: list[dict[str, Any]],
    model: SentenceTransformer,
) -> dict[str, Any]:

    passages = [chunk["text"] for chunk in chunks]

    corpus_embeddings = model.encode(
        passages,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    corpus_embeddings = np.asarray(
        corpus_embeddings,
        dtype=np.float32,
    )

    language_metrics = {
        "en": {
            "p3": [],
            "p5": [],
            "hit3": [],
            "hit5": [],
            "mrr": [],
            "recall5": [],
        },
        "ar": {
            "p3": [],
            "p5": [],
            "hit3": [],
            "hit5": [],
            "mrr": [],
            "recall5": [],
        },
    }

    for item in evaluation_set:

        if item["out_of_scope"]:
            continue

        query_embedding = model.encode(
            item["question"],
            normalize_embeddings=True,
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32,
        )

        scores = corpus_embeddings @ query_embedding

        ranking = np.argsort(-scores)

        ranked_chunks = [chunks[int(index)] for index in ranking]

        relevance = [
            is_relevant(
                chunk,
                item,
            )
            for chunk in ranked_chunks
        ]

        top3 = relevance[:3]
        top5 = relevance[:5]

        p3 = sum(top3) / 3

        p5 = sum(top5) / 5

        hit3 = float(any(top3))

        hit5 = float(any(top5))

        first_relevant_rank = None

        for rank, flag in enumerate(
            relevance,
            start=1,
        ):

            if flag:
                first_relevant_rank = rank
                break

        mrr = 1.0 / first_relevant_rank if first_relevant_rank else 0.0

        recall5 = 1.0 if any(top5) else 0.0

        language = item["language"]

        language_metrics[language]["p3"].append(p3)

        language_metrics[language]["p5"].append(p5)

        language_metrics[language]["hit3"].append(hit3)

        language_metrics[language]["hit5"].append(hit5)

        language_metrics[language]["mrr"].append(mrr)

        language_metrics[language]["recall5"].append(recall5)

    def mean(values: list[float]) -> float:

        if not values:
            return 0.0

        return sum(values) / len(values)

    result = {}

    for language in (
        "en",
        "ar",
    ):

        p3 = mean(language_metrics[language]["p3"])

        p5 = mean(language_metrics[language]["p5"])

        hit3 = mean(language_metrics[language]["hit3"])

        hit5 = mean(language_metrics[language]["hit5"])

        mrr = mean(language_metrics[language]["mrr"])

        recall5 = mean(language_metrics[language]["recall5"])

        score = 0.6 * p3 + 0.4 * p5

        result[language] = {
            "p_at_3": p3,
            "p_at_5": p5,
            "hit_at_3": hit3,
            "hit_at_5": hit5,
            "mrr": mrr,
            "recall_at_5": recall5,
            "score": score,
        }

    final_score = 0.5 * result["en"]["score"] + 0.5 * result["ar"]["score"]

    result["final_score"] = final_score

    return result


def chunk_statistics(
    chunks: list[dict[str, Any]],
) -> dict[str, Any]:

    counts = [chunk["token_count_estimate"] for chunk in chunks]

    if not counts:
        return {
            "num_chunks": 0,
        }

    return {
        "num_chunks": len(chunks),
        "avg_tokens": (sum(counts) / len(counts)),
        "min_tokens": min(counts),
        "max_tokens": max(counts),
        "recommendation_chunks": sum(
            chunk["content_type"] == "recommendation" for chunk in chunks
        ),
        "supporting_chunks": sum(
            chunk["content_type"] == "supporting" for chunk in chunks
        ),
    }


def save_chunks(
    path: Path,
    chunks: list[dict[str, Any]],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        for chunk in chunks:

            file.write(
                json.dumps(
                    chunk,
                    ensure_ascii=False,
                )
                + "\n"
            )


def main() -> None:

    print("=" * 90)
    print("FULL CHUNKING OPTIMIZATION")
    print("=" * 90)

    segments = load_jsonl(SECTIONS_PATH)

    baseline_chunks = load_jsonl(BASELINE_CHUNKS_PATH)

    evaluation_set = load_eval()

    document_metadata = document_metadata_from_existing_chunks(baseline_chunks)

    print(f"Section segments : " f"{len(segments)}")

    print(f"Evaluation queries: " f"{len(evaluation_set)}")

    print(f"Configurations   : " f"{len(CONFIGS)}")

    print(f"Embedding model  : " f"{MODEL_NAME}")

    print()

    model = SentenceTransformer(MODEL_NAME)

    results = []

    for config_name, config in CONFIGS.items():

        print()
        print("#" * 90)

        print(f"CONFIG: {config_name}")

        print(
            f"min={config.min_tokens} "
            f"target={config.target_tokens} "
            f"max={config.max_tokens} "
            f"overlap={config.overlap_tokens}"
        )

        print("#" * 90)

        start = time.perf_counter()

        chunks = build_candidate_chunks(
            segments,
            config,
        )

        add_document_metadata(
            chunks,
            document_metadata,
        )

        output_dir = OUTPUT_ROOT / config_name

        chunks_path = output_dir / "chunks.jsonl"

        save_chunks(
            chunks_path,
            chunks,
        )

        stats = chunk_statistics(chunks)

        print("\nChunk statistics:")

        for key, value in stats.items():
            print(f"  {key}: {value}")

        # Structural validation for this optimization run.
        bad_over_max = [
            chunk
            for chunk in chunks
            if chunk["token_count_estimate"] > config.max_tokens
        ]
        tiny_non_recommendations = [
            chunk
            for chunk in chunks
            if (chunk["token_count_estimate"] < 20 and not chunk["recommendation_ids"])
        ]

        print(f"  over_max_chunks: {len(bad_over_max)}")
        print(f"  tiny_structural_chunks: {len(tiny_non_recommendations)}")

        if bad_over_max:
            raise RuntimeError(f"{config_name}: found chunks above max_tokens.")
        if tiny_non_recommendations:
            raise RuntimeError(f"{config_name}: found tiny non-recommendation chunks.")

        metrics = evaluate(
            chunks,
            evaluation_set,
            model,
        )

        elapsed = time.perf_counter() - start

        result = {
            "config_name": config_name,
            "config": {
                "min_tokens": (config.min_tokens),
                "target_tokens": (config.target_tokens),
                "max_tokens": (config.max_tokens),
                "overlap_tokens": (config.overlap_tokens),
            },
            "statistics": stats,
            "metrics": metrics,
            "elapsed_seconds": elapsed,
            "chunks_path": str(chunks_path),
        }

        results.append(result)

        print("\nMetrics:")

        print(f"  EN P@3       : " f"{metrics['en']['p_at_3']:.4f}")

        print(f"  EN P@5       : " f"{metrics['en']['p_at_5']:.4f}")

        print(f"  AR P@3       : " f"{metrics['ar']['p_at_3']:.4f}")

        print(f"  AR P@5       : " f"{metrics['ar']['p_at_5']:.4f}")

        print(f"  Overall MRR  : " f"{(
                metrics['en']['mrr']
                + metrics['ar']['mrr']
            ) / 2:.4f}")

        print(f"  Recall@5     : " f"{(
                metrics['en']['recall_at_5']
                + metrics['ar']['recall_at_5']
            ) / 2:.4f}")

        print(f"  Final Score  : " f"{metrics['final_score']:.4f}")

    # --------------------------------------------------------
    # Rank configurations
    # --------------------------------------------------------

    results.sort(
        key=lambda item: (
            item["metrics"]["final_score"],
            item["metrics"]["ar"]["p_at_3"],
            item["metrics"]["en"]["p_at_3"],
            (item["metrics"]["en"]["mrr"] + item["metrics"]["ar"]["mrr"]),
        ),
        reverse=True,
    )

    for rank, result in enumerate(
        results,
        start=1,
    ):

        result["rank"] = rank

    report = {
        "model": MODEL_NAME,
        "evaluation_queries": len(evaluation_set),
        "configs": results,
    }

    OUTPUT_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print()
    print("=" * 90)
    print("FINAL CHUNK CONFIGURATION RANKING")
    print("=" * 90)

    print(
        f"{'Rank':<6}"
        f"{'Config':<30}"
        f"{'Chunks':<9}"
        f"{'EN P@3':<9}"
        f"{'AR P@3':<9}"
        f"{'EN P@5':<9}"
        f"{'AR P@5':<9}"
        f"{'MRR':<9}"
        f"{'Final':<9}"
    )

    print("-" * 90)

    for result in results:

        metrics = result["metrics"]

        stats = result["statistics"]

        avg_mrr = (metrics["en"]["mrr"] + metrics["ar"]["mrr"]) / 2

        print(
            f"{result['rank']:<6}"
            f"{result['config_name']:<30}"
            f"{stats['num_chunks']:<9}"
            f"{metrics['en']['p_at_3']:<9.3f}"
            f"{metrics['ar']['p_at_3']:<9.3f}"
            f"{metrics['en']['p_at_5']:<9.3f}"
            f"{metrics['ar']['p_at_5']:<9.3f}"
            f"{avg_mrr:<9.3f}"
            f"{metrics['final_score']:<9.3f}"
        )

    winner = results[0]

    print()
    print(f"🏆 WINNER: " f"{winner['config_name']}")

    print(f"Final score: " f"{winner['metrics']['final_score']:.4f}")

    print()
    print(f"Full report: " f"{REPORT_PATH}")

    print("=" * 90)


if __name__ == "__main__":
    main()
