"""
Tests for evidence traceability: section segments mapping and citation links.
"""

from __future__ import annotations

import pytest
from src.config.settings import get_settings
from src.utils import load_jsonl


def test_chunk_page_traceability_to_section_segments() -> None:
    settings = get_settings()
    chunks = load_jsonl(settings.paths.chunks_file)
    segments = load_jsonl(settings.paths.section_segments_file)

    section_lookup = {
        (
            seg["document_id"],
            seg.get("section_number"),
            seg["section_title"],
            seg["page_number"],
        )
        for seg in segments
    }

    for chunk in chunks:
        doc_id = chunk["document_id"]
        sec_num = chunk.get("section_number")
        sec_title = chunk["section_title"]
        for page in chunk["page_numbers"]:
            key = (doc_id, sec_num, sec_title, page)
            assert key in section_lookup, f"Chunk {chunk['chunk_id']} page {page} not traced to section_segments"
