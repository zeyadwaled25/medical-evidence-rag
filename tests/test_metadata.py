"""
Tests for chunk metadata integrity and clinical evidence requirements.
"""

from __future__ import annotations

import re
import pytest
from src.config.settings import get_settings
from src.utils import load_jsonl


def test_chunk_metadata_schema_integrity() -> None:
    settings = get_settings()
    chunks = load_jsonl(settings.paths.chunks_file)

    required_keys = {
        "chunk_id",
        "document_id",
        "document_name",
        "organization",
        "source_url",
        "section_title",
        "text",
        "page_number",
        "page_numbers",
        "recommendation_ids",
        "token_count_estimate",
        "chunk_index",
        "split_recommendation",
        "content_type",
    }

    for chunk in chunks:
        cid = chunk["chunk_id"]
        # Required keys present
        assert required_keys.issubset(chunk.keys()), f"Chunk {cid} missing fields: {required_keys - set(chunk.keys())}"

        # Valid organizations
        assert chunk["organization"] in {"NICE", "WHO"}

        # Valid source URLs
        assert chunk["source_url"].startswith("https://")

        # Page numbers
        assert isinstance(chunk["page_numbers"], list)
        assert len(chunk["page_numbers"]) >= 1
        assert chunk["page_number"] in chunk["page_numbers"]

        # Content type
        assert chunk["content_type"] in {"recommendation", "supporting"}
