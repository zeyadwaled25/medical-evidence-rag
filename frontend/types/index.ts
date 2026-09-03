/**
 * Type definitions for medical-evidence-rag frontend.
 * Mirrors backend Pydantic and Day 4 frozen contracts.
 */

export type AnswerStatus =
  | "answered"
  | "partially_supported"
  | "insufficient_evidence"
  | "out_of_scope"
  | "conflicting_evidence"
  | "generation_error"
  | "request_timeout"
  | "service_not_ready"
  | "network_error";

export type ConfidenceLevel = "high" | "medium" | "low";

export interface Claim {
  claim: string;
  evidence_ids: string[];
}

export interface Citation {
  evidence_id: string;
  document_name: string;
  organization: string;
  section_number?: string | null;
  section_title: string;
  page_numbers: number[];
  recommendation_ids: string[];
  content_type?: "recommendation" | "supporting";
}

export interface Confidence {
  level: ConfidenceLevel;
  reason: string;
}

export type StageStatus = "pending" | "running" | "completed" | "skipped" | "failed";

export interface StageTrace {
  status: StageStatus;
  duration_ms?: number | null;
  details?: Record<string, any> | null;
}

export interface PipelineTrace {
  scope_check: StageTrace;
  retrieval: StageTrace;
  reranking: StageTrace;
  generation: StageTrace;
  claim_verification: StageTrace;
  citation_integrity: StageTrace;
  timing: Record<string, number>;
}

export interface QueryResponse {
  request_id: string;
  status: AnswerStatus;
  answer?: string | null;
  claims: Claim[];
  citations: Citation[];
  confidence?: Confidence | null;
  limitation?: string | null;
  latency_ms: number;
  retrieval_confidence?: {
    level: string;
    score: number;
    top_score: number;
    score_gap: number;
    recommendation_chunk_count: number;
    document_diversity: string[];
    sufficient_evidence: boolean;
    reason: string;
  } | null;
  trace?: PipelineTrace | null;
}

export interface EvidenceChunk {
  rank: number;
  score: number;
  chunk_id: string;
  document_id: string;
  document_name: string;
  organization: string;
  source_url: string;
  section_number?: string | null;
  section_title: string;
  page_number?: number | null;
  page_numbers: number[];
  recommendation_ids: string[];
  content_type: "recommendation" | "supporting";
  text: string;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    request_id?: string | null;
  };
}

export interface HealthStatus {
  status: string;
}

export interface ReadinessStatus {
  status: string;
  retriever_ready: boolean;
  generator_ready: boolean;
  artifacts_ready: boolean;
  version: string;
}
