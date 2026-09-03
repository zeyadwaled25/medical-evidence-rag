"use client";

import React, { useState } from "react";
import { Header } from "../components/Header";
import { QueryInput } from "../components/QueryInput";
import { PipelineVisualizer } from "../components/PipelineVisualizer";
import { AnswerCard } from "../components/AnswerCard";
import { EvidencePanel } from "../components/EvidencePanel";
import { queryMedicalEvidence, ApiClientError } from "../lib/api";
import { QueryResponse } from "../types";
import { AlertTriangle, RefreshCw } from "lucide-react";

export default function HomePage() {
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStage, setLoadingStage] = useState<string>("Retrieving clinical evidence...");
  const [response, setResponse] = useState<QueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedEvidenceId, setSelectedEvidenceId] = useState<string | null>(null);
  const [lastQuery, setLastQuery] = useState<string>("");

  const abortControllerRef = React.useRef<AbortController | null>(null);
  const inFlightQueryRef = React.useRef<string | null>(null);

  const isArabic = Boolean(
    (response?.answer && /[\u0600-\u06FF]/.test(response.answer)) ||
    (lastQuery && /[\u0600-\u06FF]/.test(lastQuery))
  );

  const handleQuerySubmit = async (queryText: string) => {
    const cleanText = queryText.trim();
    if (!cleanText) return;

    // Prevent duplicate in-flight requests for the exact same query
    if (isLoading && inFlightQueryRef.current === cleanText) {
      return;
    }

    // Cancel any previous in-flight request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }

    const controller = new AbortController();
    abortControllerRef.current = controller;
    inFlightQueryRef.current = cleanText;

    setIsLoading(true);
    setResponse(null);
    setError(null);
    setSelectedEvidenceId(null);
    setLastQuery(cleanText);
    setLoadingStage("Evaluating scope & safety guardrails...");

    // Staged progress timers for user feedback
    const stageTimer1 = setTimeout(() => {
      setLoadingStage("Retrieving clinical evidence...");
    }, 800);
    const stageTimer2 = setTimeout(() => {
      setLoadingStage("Generating grounded answer...");
    }, 2400);
    const stageTimer3 = setTimeout(() => {
      setLoadingStage("Verifying citations & safety guardrails...");
    }, 8500);

    try {
      const result = await queryMedicalEvidence(cleanText, undefined, controller.signal);
      setResponse(result);
    } catch (err: any) {
      if (err instanceof ApiClientError) {
        if (err.code === "REQUEST_ABORTED") {
          // Silent ignore user-initiated aborts
          return;
        }
        setError(`[${err.code}] ${err.message}`);
      } else {
        setError(err.message || "An unexpected error occurred while communicating with the backend.");
      }
    } finally {
      clearTimeout(stageTimer1);
      clearTimeout(stageTimer2);
      clearTimeout(stageTimer3);
      setIsLoading(false);
      inFlightQueryRef.current = null;
    }
  };

  const handleSelectEvidence = (eid: string) => {
    setSelectedEvidenceId(eid);
    const element = document.getElementById(`evidence-${eid}`);
    if (element) {
      element.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", minHeight: "100vh" }}>
      <Header />

      <main className="container" style={{ flex: 1 }}>
        <QueryInput onSubmit={handleQuerySubmit} isLoading={isLoading} loadingStage={loadingStage} />

        {/* Live Pipeline Visualizer - Active during request and confirmed upon response */}
        {(isLoading || response?.trace) && (
          <div style={{ marginBottom: "2rem" }}>
            <PipelineVisualizer
              isLoading={isLoading}
              loadingStage={loadingStage}
              trace={response?.trace}
              status={response?.status}
              isArabic={isArabic}
            />
          </div>
        )}

        {error && (
          <div
            className="glass-card"
            style={{
              padding: "1.25rem",
              marginBottom: "2rem",
              borderColor: "rgba(244, 63, 94, 0.4)",
              background: "rgba(244, 63, 94, 0.1)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", color: "#fda4af" }}>
              <AlertTriangle size={20} />
              <span style={{ fontSize: "0.95rem" }}>{error}</span>
            </div>
            {lastQuery && (
              <button
                onClick={() => handleQuerySubmit(lastQuery)}
                className="submit-btn"
                style={{ padding: "0.4rem 0.8rem", fontSize: "0.8rem" }}
              >
                <RefreshCw size={12} /> Retry
              </button>
            )}
          </div>
        )}

        {response && (
          <div className="results-grid">
            <AnswerCard
              response={response}
              onSelectEvidence={handleSelectEvidence}
              selectedEvidenceId={selectedEvidenceId}
              onRetry={lastQuery ? () => handleQuerySubmit(lastQuery) : undefined}
            />

            <EvidencePanel
              citations={response.citations}
              selectedEvidenceId={selectedEvidenceId}
              isArabic={Boolean(response.answer && /[\u0600-\u06FF]/.test(response.answer))}
            />
          </div>
        )}
      </main>

      <footer className="footer">
        <div className="container">
          <p>
            Medical Evidence RAG • Calibrated Clinical Decision Support • Contract Version v1.0 (Day 4 Freeze)
          </p>
          <p style={{ marginTop: "0.25rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
            Guidelines: NICE NG136 (2019/2023) & WHO Guideline for Pharmacological Treatment of Hypertension (2021)
          </p>
        </div>
      </footer>
    </div>
  );
}
