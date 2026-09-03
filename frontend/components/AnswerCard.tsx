"use client";

import React from "react";
import { Clock, AlertCircle } from "lucide-react";
import { QueryResponse } from "../types";
import { StatusBadge } from "./StatusBadge";
import { ConfidenceBadge } from "./ConfidenceBadge";
import { ClaimsList } from "./ClaimsList";
import { WhyThisAnswer } from "./WhyThisAnswer";
import { SystemInsight } from "./SystemInsight";

interface AnswerCardProps {
  response: QueryResponse;
  onSelectEvidence: (eid: string) => void;
  selectedEvidenceId: string | null;
  onRetry?: () => void;
}

export const AnswerCard: React.FC<AnswerCardProps> = ({
  response,
  onSelectEvidence,
  selectedEvidenceId,
  onRetry,
}) => {
  const isArabic = Boolean(
    response.answer && /[\u0600-\u06FF]/.test(response.answer)
  );

  const isOperationalError = [
    "generation_error",
    "request_timeout",
    "service_not_ready",
    "network_error",
  ].includes(response.status);

  const getOperationalErrorMessage = (status: string, answerText?: string | null): string => {
    if (answerText && answerText.trim() && !answerText.includes("Traceback")) {
      return answerText;
    }
    switch (status) {
      case "generation_error":
        return "Generation service failed before a validated clinical answer could be produced.";
      case "request_timeout":
        return "Request timed out before a validated response was produced.";
      case "service_not_ready":
        return "Service components or data artifacts are not fully initialized.";
      case "network_error":
        return "Unable to reach the clinical API server. Please verify your connection.";
      default:
        return "An operational service error occurred while processing your request.";
    }
  };

  return (
    <div className="glass-card answer-card">
      <div className="answer-header">
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
          <StatusBadge status={response.status} />
          {!isOperationalError && response.confidence && (
            <ConfidenceBadge
              level={response.confidence.level}
              reason={response.confidence.reason}
            />
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.3rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
          <Clock size={12} />
          <span>{response.latency_ms.toFixed(0)} ms</span>
        </div>
      </div>

      {isOperationalError ? (
        <div style={{ padding: "1rem 0" }}>
          <div className="limitation-box" style={{ borderColor: "rgba(244, 63, 94, 0.4)", background: "rgba(244, 63, 94, 0.08)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontWeight: 600, marginBottom: "0.4rem", color: "#fda4af" }}>
              <AlertCircle size={15} />
              <span>Operational Service Notice:</span>
            </div>
            <p style={{ color: "#fecdd3", fontSize: "0.92rem", lineHeight: 1.5 }}>
              {getOperationalErrorMessage(response.status, response.answer)}
            </p>
            {onRetry && (
              <button
                onClick={onRetry}
                className="submit-btn"
                style={{ marginTop: "0.75rem", padding: "0.4rem 0.9rem", fontSize: "0.82rem" }}
              >
                Retry Query
              </button>
            )}
          </div>
        </div>
      ) : (
        <>
          {response.answer && (
            <div className={`answer-body ${isArabic ? "arabic-text" : ""}`}>
              {response.answer}
            </div>
          )}

          {response.limitation && (
            <div className={`limitation-box ${isArabic ? "arabic-text" : ""}`}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontWeight: 600, marginBottom: "0.2rem" }}>
                <AlertCircle size={14} />
                <span>{isArabic ? "تنبيه سريري وحدود الأدلة:" : "Clinical Limitation & Scope Notice:"}</span>
              </div>
              <p>{response.limitation}</p>
            </div>
          )}

          {/* Why This Answer - Provenance Breakdown */}
          <WhyThisAnswer response={response} isArabic={isArabic} />

          {/* Claims List */}
          <ClaimsList
            claims={response.claims}
            onSelectEvidence={onSelectEvidence}
            selectedEvidenceId={selectedEvidenceId}
            isArabic={isArabic}
          />

          {/* System Insight - Real Trace & Metrics */}
          <SystemInsight response={response} isArabic={isArabic} />
        </>
      )}
    </div>
  );
};
