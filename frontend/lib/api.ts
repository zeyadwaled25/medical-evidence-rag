/**
 * Typed API Client for medical-evidence-rag FastAPI backend.
 */

import {
  EvidenceChunk,
  HealthStatus,
  QueryResponse,
  ReadinessStatus,
} from "../types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiClientError extends Error {
  code: string;
  requestId?: string | null;

  constructor(message: string, code: string = "CLIENT_ERROR", requestId?: string | null) {
    super(message);
    this.name = "ApiClientError";
    this.code = code;
    this.requestId = requestId;
  }
}

export async function queryMedicalEvidence(
  query: string,
  requestId?: string,
  signal?: AbortSignal
): Promise<QueryResponse> {
  const cleanQuery = query.trim();
  if (!cleanQuery) {
    throw new ApiClientError("Query cannot be empty.", "INVALID_QUERY");
  }

  const payload: { query: string; request_id?: string } = { query: cleanQuery };
  if (requestId) {
    payload.request_id = requestId;
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(requestId ? { "X-Request-ID": requestId } : {}),
      },
      body: JSON.stringify(payload),
      signal,
    });
  } catch (fetchErr: any) {
    if (fetchErr.name === "AbortError") {
      throw new ApiClientError("Query was cancelled by user.", "REQUEST_ABORTED", requestId);
    }
    throw new ApiClientError(
      `Network connection failed: ${fetchErr.message || "Unable to reach FastAPI backend."}`,
      "NETWORK_ERROR",
      requestId
    );
  }

  let data: any;
  try {
    data = await response.json();
  } catch (jsonErr: any) {
    throw new ApiClientError(
      `Failed to parse backend response (HTTP ${response.status})`,
      "MALFORMED_RESPONSE",
      requestId
    );
  }

  if (!response.ok) {
    const errorDetail = data?.error;
    throw new ApiClientError(
      errorDetail?.message || `API error (HTTP ${response.status})`,
      errorDetail?.code || "API_ERROR",
      errorDetail?.request_id
    );
  }

  return data as QueryResponse;
}

export async function getEvidenceChunk(chunkId: string, signal?: AbortSignal): Promise<EvidenceChunk> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/evidence/${encodeURIComponent(chunkId)}`, { signal });
  } catch (err: any) {
    if (err.name === "AbortError") {
      throw new ApiClientError("Evidence lookup aborted.", "REQUEST_ABORTED");
    }
    throw new ApiClientError(`Evidence network error: ${err.message}`, "NETWORK_ERROR");
  }

  const data = await response.json();

  if (!response.ok) {
    const errorDetail = data?.error;
    throw new ApiClientError(
      errorDetail?.message || `Evidence chunk ${chunkId} not found.`,
      errorDetail?.code || "CHUNK_NOT_FOUND",
      errorDetail?.request_id
    );
  }

  return data as EvidenceChunk;
}

export async function getHealth(signal?: AbortSignal): Promise<HealthStatus> {
  const response = await fetch(`${API_BASE_URL}/health`, { signal });
  if (!response.ok) {
    throw new ApiClientError("Health check failed", "SERVICE_UNHEALTHY");
  }
  return response.json();
}

export async function getReadiness(signal?: AbortSignal): Promise<ReadinessStatus> {
  const response = await fetch(`${API_BASE_URL}/ready`, { signal });
  if (!response.ok) {
    throw new ApiClientError("Service not ready", "SERVICE_NOT_READY");
  }
  return response.json();
}
