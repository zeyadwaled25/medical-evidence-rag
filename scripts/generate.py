from __future__ import annotations

import argparse
import json

from src.generation import OpenAIGroundedGenerator
from src.retrieval.service import EvidenceRetriever


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--query",
        required=True,
    )

    args = parser.parse_args()

    retriever = EvidenceRetriever()

    evidence_pack = retriever.retrieve_pack(
        args.query
    )

    generator = OpenAIGroundedGenerator()

    answer = generator.generate(
        evidence_pack
    )

    print(
        json.dumps(
            answer.to_dict(),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()