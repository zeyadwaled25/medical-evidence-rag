"use client";

import React, { useEffect, useState } from "react";
import { Database, FileText, ChevronDown, ChevronUp, ExternalLink, Award, FileQuestion } from "lucide-react";
import { Citation, EvidenceChunk } from "../types";
import { getEvidenceChunk } from "../lib/api";

interface EvidencePanelProps {
  citations: Citation[];
  selectedEvidenceId?: string | null;
  isArabic?: boolean;
}

export const EvidencePanel: React.FC<EvidencePanelProps> = ({
  citations,
  selectedEvidenceId,
  isArabic = false,
}) => {
  const [expandedChunks, setExpandedChunks] = useState<Record<string, boolean>>({});
  const [chunkDetails, setChunkDetails] = useState<Record<string, EvidenceChunk>>({});
  const [loadingChunks, setLoadingChunks] = useState<Record<string, boolean>>({});
  const [activeHighlightId, setActiveHighlightId] = useState<string | null>(null);

  // Auto-expand and fetch if selected from claim, and pulse highlight
  useEffect(() => {
    if (selectedEvidenceId) {
      setExpandedChunks((prev) => ({ ...prev, [selectedEvidenceId]: true }));
      fetchChunk(selectedEvidenceId);
      setActiveHighlightId(selectedEvidenceId);

      // Smooth scroll into view
      const scrollTimer = setTimeout(() => {
        const el = document.getElementById(`evidence-${selectedEvidenceId}`);
        if (el) {
          el.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }, 50);

      // Remove temporary highlight after 3.5 seconds
      const fadeTimer = setTimeout(() => {
        setActiveHighlightId((prev) => (prev === selectedEvidenceId ? null : prev));
      }, 3500);

      return () => {
        clearTimeout(scrollTimer);
        clearTimeout(fadeTimer);
      };
    }
  }, [selectedEvidenceId]);

  const toggleExpand = async (eid: string) => {
    const isNowExpanded = !expandedChunks[eid];
    setExpandedChunks((prev) => ({ ...prev, [eid]: isNowExpanded }));

    if (isNowExpanded && !chunkDetails[eid]) {
      await fetchChunk(eid);
    }
  };

  const fetchChunk = async (eid: string) => {
    if (chunkDetails[eid] || loadingChunks[eid]) return;
    try {
      setLoadingChunks((prev) => ({ ...prev, [eid]: true }));
      const chunk = await getEvidenceChunk(eid);
      setChunkDetails((prev) => ({ ...prev, [eid]: chunk }));
    } catch (err) {
      console.warn("Failed to fetch full chunk text:", err);
    } finally {
      setLoadingChunks((prev) => ({ ...prev, [eid]: false }));
    }
  };

  if (!citations || citations.length === 0) {
    return (
      <div className="glass-card evidence-panel">
        <div className="evidence-header">
          <h3 className="claims-section-title">
            {isArabic ? "سجل الأدلة والتتبّع" : "Traceable Evidence Provenance"}
          </h3>
        </div>
        <p style={{ color: "var(--text-muted)", fontSize: "0.88rem" }}>
          {isArabic
            ? "لا توجد أدلة سريرية مرفقة بهذا الرد (حالة رفض أو عدم توفر أدلة كافية)."
            : "No evidence chunks are cited in this response (Refusal or Insufficient Evidence status)."}
        </p>
      </div>
    );
  }

  return (
    <div className="glass-card evidence-panel">
      <div className="evidence-header">
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <Database size={16} color="var(--accent-blue)" />
          <h3 className="claims-section-title" style={{ margin: 0 }}>
            {isArabic ? "سجل الأدلة والتتبّع" : "Traceable Evidence Provenance"}
          </h3>
        </div>
        <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
          {citations.length} {citations.length === 1 ? "Citation" : "Citations"}
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {citations.map((cit) => {
          const eid = cit.evidence_id;
          const isSelected = selectedEvidenceId === eid;
          const isExpanded = expandedChunks[eid] ?? false;
          const chunkData = chunkDetails[eid];
          const isLoading = loadingChunks[eid] ?? false;

          const isNice = cit.organization.toUpperCase() === "NICE";
          const isRec = cit.content_type === "recommendation" || (!cit.content_type && cit.recommendation_ids.length > 0);

          return (
            <div
              key={eid}
              id={`evidence-${eid}`}
              className={`evidence-card ${activeHighlightId === eid ? "active-highlight" : ""}`}
            >
              <div className="evidence-meta">
                <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                  <span className={`guideline-badge ${isNice ? "badge-nice" : "badge-who"}`}>
                    {cit.organization}
                  </span>
                  <span
                    className={`content-type-badge ${isRec ? "content-type-rec" : "content-type-sup"}`}
                  >
                    {isRec ? (
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem", fontWeight: 700 }}>
                        <Award size={11} /> DIRECT RECOMMENDATION
                      </span>
                    ) : (
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem", fontWeight: 600 }}>
                        <FileQuestion size={11} /> SUPPORTING CONTEXT
                      </span>
                    )}
                  </span>
                </div>

                <button
                  onClick={() => toggleExpand(eid)}
                  style={{
                    background: "none",
                    border: "none",
                    color: "var(--text-muted)",
                    cursor: "pointer",
                    display: "flex",
                    alignItems: "center",
                    gap: "0.2rem",
                    fontSize: "0.75rem",
                  }}
                >
                  <span>{isExpanded ? "Collapse" : "View Chunk Text"}</span>
                  {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                </button>
              </div>

              <div>
                <h4 style={{ fontSize: "0.9rem", color: "#fff", fontWeight: 600 }}>
                  {cit.document_name}
                </h4>
                <p style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>
                  {cit.section_number ? `Section ${cit.section_number}: ` : ""}
                  {cit.section_title}
                </p>
              </div>

              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", fontSize: "0.74rem" }}>
                {cit.page_numbers.length > 0 && (
                  <span style={{ color: "var(--text-muted)" }}>
                    Pages: {cit.page_numbers.join(", ")}
                  </span>
                )}
                {cit.recommendation_ids.length > 0 && (
                  <span style={{ color: "#34d399", fontWeight: 500 }}>
                    Rec IDs: {cit.recommendation_ids.join(", ")}
                  </span>
                )}
                <span style={{ color: "var(--text-muted)", marginLeft: "auto" }}>
                  ID: {eid}
                </span>
              </div>

              {isExpanded && (
                <div className="evidence-text-box">
                  {isLoading ? (
                    <p style={{ color: "var(--text-muted)" }}>Loading evidence text from corpus...</p>
                  ) : chunkData?.text ? (
                    <p style={{ whiteSpace: "pre-wrap" }}>{chunkData.text}</p>
                  ) : (
                    <p style={{ color: "var(--text-muted)" }}>
                      Backend citation derived from {cit.organization} Guideline (Section {cit.section_number || "N/A"}).
                    </p>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
