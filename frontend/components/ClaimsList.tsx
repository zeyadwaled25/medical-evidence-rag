"use client";

import React from "react";
import { BookmarkCheck, ExternalLink } from "lucide-react";
import { Claim } from "../types";

interface ClaimsListProps {
  claims: Claim[];
  onSelectEvidence?: (evidenceId: string) => void;
  selectedEvidenceId?: string | null;
  isArabic?: boolean;
}

export const ClaimsList: React.FC<ClaimsListProps> = ({
  claims,
  onSelectEvidence,
  selectedEvidenceId,
  isArabic = false,
}) => {
  if (!claims || claims.length === 0) {
    return null;
  }

  return (
    <div>
      <h3 className="claims-section-title">
        {isArabic ? "الادعاءات السريرية الموثقة بالأدلة" : "Synthesized Clinical Claims"}
      </h3>
      <div>
        {claims.map((item, idx) => (
          <div key={idx} className="claim-item">
            <p className={`claim-text ${isArabic ? "arabic-text" : ""}`}>
              {item.claim}
            </p>
            <div className="citation-chips">
              {item.evidence_ids.map((eid) => {
                const isSelected = selectedEvidenceId === eid;
                return (
                  <button
                    key={eid}
                    onClick={() => onSelectEvidence && onSelectEvidence(eid)}
                    className={`citation-chip ${isSelected ? "active" : ""}`}
                    title="Click to view evidence provenance"
                  >
                    <BookmarkCheck size={12} />
                    <span>{eid}</span>
                    <ExternalLink size={10} />
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
