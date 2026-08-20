"use client";

import React from "react";
import { Shield, ShieldAlert, ShieldCheck } from "lucide-react";
import { ConfidenceLevel } from "../types";

interface ConfidenceBadgeProps {
  level: ConfidenceLevel;
  reason?: string;
}

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({ level, reason }) => {
  switch (level) {
    case "high":
      return (
        <span className="confidence-pill conf-high" title={reason || "High calibrated evidence consensus"}>
          <ShieldCheck size={13} /> High Confidence
        </span>
      );
    case "medium":
      return (
        <span className="confidence-pill conf-medium" title={reason || "Moderate evidence consensus"}>
          <Shield size={13} /> Medium Confidence
        </span>
      );
    case "low":
    default:
      return (
        <span className="confidence-pill conf-low" title={reason || "Low evidence support or safe limitation"}>
          <ShieldAlert size={13} /> Low Confidence
        </span>
      );
  }
};
