"""
Dense semantic retriever using BAAI/bge-m3 cosine similarity.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
from sentence_transformers import SentenceTransformer

from src.config.settings import get_settings
from src.utils import load_jsonl, load_npz_embeddings


class DenseRetriever:
    """
    Dense semantic retriever using BGE-M3 normalized embeddings.
    Since embeddings are L2 normalized, dot product equals cosine similarity.
    """

    def __init__(
        self,
        embeddings_path: Path | str | None = None,
        chunks_path: Path | str | None = None,
        model_name: str | None = None,
        model: SentenceTransformer | None = None,
    ) -> None:
        settings = get_settings()
        self.embeddings_path = Path(embeddings_path or settings.paths.embeddings_file)
        self.chunks_path = Path(chunks_path or settings.paths.chunks_file)
        self.model_name = model_name or settings.embeddings.model_name

        self.model = model

        self._load_embeddings()
        self._load_chunks()
        self._validate_mapping()

    def _load_embeddings(self) -> None:
        self.embeddings, self.embedding_chunk_ids = load_npz_embeddings(self.embeddings_path)

        if self.embeddings.ndim != 2:
            raise ValueError("Embeddings must be a 2D matrix.")

        if not np.isfinite(self.embeddings).all():
            raise ValueError("Embeddings contain NaN or Inf values.")

    def _load_chunks(self) -> None:
        self.chunks = load_jsonl(self.chunks_path)

    def _validate_mapping(self) -> None:
        chunk_ids = [chunk["chunk_id"] for chunk in self.chunks]

        if len(chunk_ids) != len(self.embedding_chunk_ids):
            raise ValueError(
                f"Chunk count ({len(chunk_ids)}) does not match embeddings count ({len(self.embedding_chunk_ids)})."
            )

        if chunk_ids != self.embedding_chunk_ids:
            raise ValueError("Chunk ID ordering in chunks.jsonl does not match final_embeddings.npz.")

        if self.embeddings.shape[0] != len(self.chunks):
            raise ValueError("Embedding matrix row count does not match chunk count.")

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single clinical search query into a unit-normalized float32 vector."""
        if not query or not query.strip():
            raise ValueError("Query string cannot be empty.")
        vector = self.model.encode(query, normalize_embeddings=True)
        return np.asarray(vector, dtype=np.float32)

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        """
        Retrieve top_k semantic matches for a query.
        Returns list of chunks with 'rank' (1-indexed) and 'score' (cosine similarity).
        """
        if top_k <= 0:
            raise ValueError("top_k must be > 0.")

        query_vector = self.encode_query(query)
        scores = self.embeddings @ query_vector
        ranking = np.argsort(-scores)[:top_k]

        results: list[dict[str, Any]] = []
        for rank, index in enumerate(ranking, start=1):
            idx = int(index)
            chunk = dict(self.chunks[idx])
            chunk["rank"] = rank
            chunk["score"] = float(scores[idx])
            chunk["dense_score"] = float(scores[idx])
            results.append(chunk)

        return results