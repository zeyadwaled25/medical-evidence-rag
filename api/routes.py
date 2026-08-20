"""
FastAPI Routes for medical-evidence-rag.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any
from fastapi import APIRouter, Depends, Request, status

from api.dependencies import (
    get_app_settings,
    get_chunks_registry,
    get_generator,
    get_retriever,
)
import asyncio
from api.errors import ChunkNotFoundError, InvalidQueryError, RequestTimeoutError, ServiceNotReadyError
from api.schemas import (
    CitationModel,
    ClaimModel,
    ConfidenceModel,
    EvidenceChunkModel,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    ReadinessResponse,
)
from src.config.settings import Settings
from src.evidence import EvidencePack, GroundedAnswer
from src.generation import OpenAIGroundedGenerator
from src.retrieval.service import EvidenceRetriever
from src.safety import assess_retrieval_confidence

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Basic liveness check",
    tags=["System"],
)
async def health_check() -> HealthResponse:
    """Return basic process liveness status."""
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness check",
    tags=["System"],
)
async def readiness_check(
    settings: Settings = Depends(get_app_settings),
    retriever: EvidenceRetriever = Depends(get_retriever),
    generator: OpenAIGroundedGenerator = Depends(get_generator),
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> ReadinessResponse:
    """
    Verify that official artifacts, retrieval pipelines, and generator clients are ready.
    Returns 200 when ready, 503 when not ready.
    """
    chunks_ready = settings.paths.chunks_file.exists() and bool(chunks_map)
    embeddings_ready = settings.paths.embeddings_file.exists()
    retriever_ready = retriever is not None
    generator_ready = generator is not None

    if not (chunks_ready and embeddings_ready and retriever_ready and generator_ready):
        raise ServiceNotReadyError(
            f"Readiness check failed: chunks_ready={chunks_ready}, "
            f"embeddings_ready={embeddings_ready}, retriever_ready={retriever_ready}, "
            f"generator_ready={generator_ready}"
        )

    return ReadinessResponse(
        status="ready",
        retriever_ready=retriever_ready,
        generator_ready=generator_ready,
        artifacts_ready=chunks_ready and embeddings_ready,
        version=settings.project.version,
    )


@router.post(
    "/api/v1/query",
    response_model=QueryResponse,
    summary="Execute grounded medical clinical query",
    tags=["Clinical Query"],
)
async def execute_query(
    query_req: QueryRequest,
    raw_request: Request,
    settings: Settings = Depends(get_app_settings),
    retriever: EvidenceRetriever = Depends(get_retriever),
    generator: OpenAIGroundedGenerator = Depends(get_generator),
) -> QueryResponse:
    """
    Execute full grounded clinical query pipeline:
    1. Guardrail 1: Input Risk Classification (Scope & Safety)
    2. Frozen Day 2 Evidence Retrieval (Dense BGE-M3 + BM25 V2 + RRF + Cross-Encoder)
    3. Guardrail 2: Retrieval Confidence Assessment
    4. Grounded LLM Generation with prompt injection defense
    5. Structural Grounding & Source Attribution Validation
    6. Guardrail 3: Unsupported Claim Detection (with at most 1 constrained regeneration)
    7. Backend Citation Derivation strictly from verified EvidenceChunk metadata
    8. Strict Confidence Calibration
    """
    t_start = time.perf_counter()
    req_id = query_req.request_id or getattr(raw_request.state, "request_id", str(uuid.uuid4()))
    raw_request.state.request_id = req_id
    clean_query = query_req.query.strip()

    if not clean_query:
        raise InvalidQueryError("Query cannot be empty or contain only whitespace.")

    if len(clean_query) > settings.api.max_query_length:
        raise InvalidQueryError(f"Query length ({len(clean_query)}) exceeds maximum allowed ({settings.api.max_query_length}).")

    logger.info("Processing clinical query [req_id=%s]: %s...", req_id, clean_query[:80])

    def _sync_pipeline() -> tuple[GroundedAnswer, Any, float, float]:
        t0 = time.perf_counter()
        ev_pack: EvidencePack = retriever.retrieve_pack(clean_query)
        r_conf = assess_retrieval_confidence(ev_pack)
        t_ret = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        ans: GroundedAnswer = generator.generate(ev_pack)
        t_gen = (time.perf_counter() - t1) * 1000.0
        return ans, r_conf, t_ret, t_gen

    try:
        answer, ret_conf, t_ret_ms, t_gen_ms = await asyncio.wait_for(
            asyncio.to_thread(_sync_pipeline),
            timeout=settings.api.request_timeout,
        )
    except asyncio.TimeoutError:
        logger.error("Clinical query timed out after %.1fs [req_id=%s]", settings.api.request_timeout, req_id)
        raise RequestTimeoutError(
            f"The clinical query timed out after {settings.api.request_timeout:.0f}s before completing."
        )

    latency_ms = (time.perf_counter() - t_start) * 1000.0

    logger.info(
        "Completed query [req_id=%s] in %.1fms (ret=%.1fms, gen=%.1fms) | status=%s | claims=%d | citations=%d | confidence=%s",
        req_id,
        latency_ms,
        t_ret_ms,
        t_gen_ms,
        answer.status.value,
        len(answer.claims),
        len(answer.citations),
        answer.confidence.level.value if answer.confidence else "none",
    )

    return QueryResponse(
        request_id=req_id,
        status=answer.status.value,
        answer=answer.answer,
        claims=[
            ClaimModel(claim=c.claim, evidence_ids=list(c.evidence_ids))
            for c in answer.claims
        ],
        citations=[
            CitationModel(
                evidence_id=cit.evidence_id,
                document_name=cit.document_name,
                organization=cit.organization,
                section_number=cit.section_number,
                section_title=cit.section_title,
                page_numbers=list(cit.page_numbers),
                recommendation_ids=list(cit.recommendation_ids),
                content_type=getattr(cit, "content_type", "recommendation"),
            )
            for cit in answer.citations
        ],
        confidence=(
            ConfidenceModel(
                level=answer.confidence.level.value,
                reason=answer.confidence.reason,
            )
            if answer.confidence is not None
            else None
        ),
        limitation=answer.limitation,
        latency_ms=round(latency_ms, 2),
        retrieval_confidence=ret_conf.to_dict(),
    )


@router.get(
    "/api/v1/evidence/{chunk_id}",
    response_model=EvidenceChunkModel,
    summary="Retrieve traceable evidence chunk metadata",
    tags=["Evidence"],
)
async def get_evidence_chunk(
    chunk_id: str,
    chunks_map: dict[str, dict[str, Any]] = Depends(get_chunks_registry),
) -> EvidenceChunkModel:
    """
    Retrieve official traceable metadata and text for a given evidence chunk ID.
    Raises 404 if the chunk is not part of the official guideline corpus.
    """
    if chunk_id not in chunks_map:
        raise ChunkNotFoundError(chunk_id)

    raw_item = chunks_map[chunk_id]
    return EvidenceChunkModel(
        rank=1,
        score=1.0,
        chunk_id=raw_item["chunk_id"],
        document_id=raw_item["document_id"],
        document_name=raw_item["document_name"],
        organization=raw_item["organization"],
        source_url=raw_item["source_url"],
        section_number=raw_item.get("section_number"),
        section_title=raw_item.get("section_title", ""),
        page_number=raw_item.get("page_number"),
        page_numbers=raw_item.get("page_numbers", []),
        recommendation_ids=raw_item.get("recommendation_ids", []),
        content_type=raw_item.get("content_type", "supporting"),
        text=raw_item["text"],
    )
