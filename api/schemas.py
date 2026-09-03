"""
Pydantic API Schemas mirroring frozen Day 4 data contracts.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Incoming user clinical query request."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Clinical query in English or Arabic regarding adult hypertension guidelines.",
        examples=["What is the recommended first-line medication for hypertension in a 45-year-old non-Black patient?"],
    )
    request_id: Optional[str] = Field(
        default=None,
        description="Optional client-provided correlation ID.",
    )


class ClaimModel(BaseModel):
    """Clinical claim and its cited evidence chunk IDs."""

    claim: str = Field(..., description="Synthesized clinical claim text.")
    evidence_ids: list[str] = Field(..., description="Traceable chunk IDs supporting this claim.")


class CitationModel(BaseModel):
    """Human-readable citation derived exclusively from verified EvidenceChunk metadata."""

    evidence_id: str
    document_name: str
    organization: str
    section_number: Optional[str] = None
    section_title: str
    page_numbers: list[int]
    recommendation_ids: list[str]
    content_type: str = "recommendation"


class ConfidenceModel(BaseModel):
    """Qualitative calibrated confidence label."""

    level: str = Field(..., description="Calibrated level: 'high', 'medium', or 'low'.")
    reason: str = Field(..., description="Explanation of confidence calibration factors.")


class StageTraceModel(BaseModel):
    """Observability trace model for an individual pipeline stage."""

    status: str = Field(..., description="Stage status: 'pending', 'running', 'completed', 'skipped', or 'failed'")
    duration_ms: Optional[float] = Field(default=None, description="Stage execution duration in milliseconds if measured")
    details: Optional[dict[str, Any]] = Field(default=None, description="Safe stage-specific metrics")


class PipelineTraceModel(BaseModel):
    """End-to-end request-level observability trace."""

    scope_check: StageTraceModel
    retrieval: StageTraceModel
    reranking: StageTraceModel
    generation: StageTraceModel
    claim_verification: StageTraceModel
    citation_integrity: StageTraceModel
    timing: dict[str, float] = Field(default_factory=dict, description="Measured execution durations in milliseconds")


class QueryResponse(BaseModel):
    """Full structured grounded answer response."""

    request_id: str
    status: str = Field(..., description="Outcome: answered, partially_supported, insufficient_evidence, out_of_scope, conflicting_evidence")
    answer: Optional[str] = None
    claims: list[ClaimModel] = Field(default_factory=list)
    citations: list[CitationModel] = Field(default_factory=list)
    confidence: Optional[ConfidenceModel] = None
    limitation: Optional[str] = None
    latency_ms: float = Field(..., description="Total end-to-end processing latency in milliseconds.")
    retrieval_confidence: Optional[dict[str, Any]] = None
    trace: Optional[PipelineTraceModel] = None


class EvidenceChunkModel(BaseModel):
    """Official traceable evidence chunk metadata and text."""

    rank: int = 1
    score: float
    chunk_id: str
    document_id: str
    document_name: str
    organization: str
    source_url: str
    section_number: Optional[str] = None
    section_title: str
    page_number: Optional[int] = None
    page_numbers: list[int]
    recommendation_ids: list[str]
    content_type: str
    text: str


class HealthResponse(BaseModel):
    """Basic service liveness response."""

    status: str = "ok"


class ReadinessResponse(BaseModel):
    """Service readiness probe response."""

    status: str = "ready"
    retriever_ready: bool = True
    generator_ready: bool = True
    artifacts_ready: bool = True
    version: str = "1.0.0"


class ApiErrorDetail(BaseModel):
    """Structured error payload."""

    code: str
    message: str
    request_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardized top-level error response envelope."""

    error: ApiErrorDetail
