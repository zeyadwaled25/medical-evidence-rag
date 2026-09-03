"use client";

import React, { useState } from "react";
import {
  ShieldAlert,
  Search,
  Layers,
  Cpu,
  CheckCircle,
  FileCheck,
  ChevronDown,
  ChevronUp,
  Clock,
  AlertCircle,
  MinusCircle,
  CheckCircle2,
  Loader2,
  Activity,
} from "lucide-react";
import { PipelineTrace, StageStatus } from "../types";

interface PipelineVisualizerProps {
  isLoading: boolean;
  loadingStage?: string;
  trace?: PipelineTrace | null;
  status?: string | null;
  isArabic?: boolean;
}

export type PipelineStageKey =
  | "scope_check"
  | "retrieval"
  | "reranking"
  | "generation"
  | "claim_verification"
  | "citation_integrity";

interface StageConfig {
  id: PipelineStageKey;
  labelEn: string;
  labelAr: string;
  subtitleEn: string;
  subtitleAr: string;
  icon: React.ElementType;
}

const STAGES: StageConfig[] = [
  {
    id: "scope_check",
    labelEn: "1. Scope & Safety Check",
    labelAr: "١. فحص النطاق والسلامة",
    subtitleEn: "Guardrail 1: Input Risk Classification",
    subtitleAr: "حاجز الأمان ١: تصنيف المخاطر والنطاق",
    icon: ShieldAlert,
  },
  {
    id: "retrieval",
    labelEn: "2. Hybrid Retrieval",
    labelAr: "٢. الاسترجاع الهجين",
    subtitleEn: "Dense BGE-M3 + BM25 V2",
    subtitleAr: "التضمين الدلالي BGE-M3 + خوارزمية BM25 V2",
    icon: Search,
  },
  {
    id: "reranking",
    labelEn: "3. Relevance Reranking",
    labelAr: "٣. إعادة الترتيب الدلالي",
    subtitleEn: "RRF + Metadata-Aware Cross-Encoder",
    subtitleAr: "دمج RRF + نموذج Cross-Encoder المعزز",
    icon: Layers,
  },
  {
    id: "generation",
    labelEn: "4. Grounded Generation",
    labelAr: "٤. التوليد المقيد بالأدلة",
    subtitleEn: "Constrained LLM with Injection Defense",
    subtitleAr: "توليد منضبط محمي من حقن التعليمات",
    icon: Cpu,
  },
  {
    id: "claim_verification",
    labelEn: "5. Claim Verification",
    labelAr: "٥. التحقق من الادعاءات",
    subtitleEn: "Guardrail 3: Unsupported Claim Detection",
    subtitleAr: "حاجز الأمان ٣: كشف الادعاءات غير الموثقة",
    icon: CheckCircle,
  },
  {
    id: "citation_integrity",
    labelEn: "6. Citation Derivation",
    labelAr: "٦. اشتقاق الاستشهادات",
    subtitleEn: "Deterministic Backend Metadata Provenance",
    subtitleAr: "إسناد حتمي حصري من بيانات الكتل المعتمدة",
    icon: FileCheck,
  },
];

export const PipelineVisualizer: React.FC<PipelineVisualizerProps> = ({
  isLoading,
  loadingStage = "Retrieving clinical evidence...",
  trace,
  status,
  isArabic = false,
}) => {
  const [isExpanded, setIsExpanded] = useState(true);

  if (!isLoading && !trace) {
    return null;
  }

  // Determine stage visual state
  const getStageState = (stageKey: PipelineStageKey): {
    status: StageStatus;
    badgeText: string;
    detailsText?: string;
  } => {
    if (isLoading) {
      // In-flight client lifecycle mapping
      if (stageKey === "scope_check") {
        return { status: "completed", badgeText: "Evaluating Scope" };
      }
      if (stageKey === "retrieval" || stageKey === "reranking") {
        if (loadingStage.includes("Generating") || loadingStage.includes("Verifying")) {
          return { status: "completed", badgeText: "Retrieved" };
        }
        return { status: "running", badgeText: "Searching corpus..." };
      }
      if (stageKey === "generation") {
        if (loadingStage.includes("Verifying")) {
          return { status: "completed", badgeText: "Generated" };
        }
        if (loadingStage.includes("Generating")) {
          return { status: "running", badgeText: "Synthesizing answer..." };
        }
        return { status: "pending", badgeText: "Queued" };
      }
      if (stageKey === "claim_verification" || stageKey === "citation_integrity") {
        if (loadingStage.includes("Verifying")) {
          return { status: "running", badgeText: "Verifying claims..." };
        }
        return { status: "pending", badgeText: "Queued" };
      }
      return { status: "pending", badgeText: "Pending" };
    }

    // Backend trace confirmed data
    if (!trace) {
      return { status: "pending", badgeText: "Pending" };
    }

    const stageData = trace[stageKey];
    if (!stageData) {
      return { status: "pending", badgeText: "Pending" };
    }

    const st = stageData.status as StageStatus;
    const dur = stageData.duration_ms ? `${stageData.duration_ms.toFixed(0)}ms` : "";

    if (st === "skipped") {
      const reason = stageData.details?.reason || (isArabic ? "تم التجاوز للأمان" : "Skipped for safety");
      return { status: "skipped", badgeText: isArabic ? "تم التجاوز" : "Skipped", detailsText: reason };
    }

    if (st === "failed") {
      const reason = stageData.details?.reason || (isArabic ? "فشلت المرحلة" : "Stage failed");
      return { status: "failed", badgeText: isArabic ? "فشل" : "Failed", detailsText: reason };
    }

    // Completed with real details
    let detailsStr = dur;
    if (stageKey === "scope_check" && stageData.details) {
      const lang = stageData.details.language?.toUpperCase() || "EN";
      const risk = stageData.details.risk_class || "in_scope";
      detailsStr = `${dur ? dur + " • " : ""}${risk} (${lang})`;
    } else if (stageKey === "retrieval" && stageData.details) {
      const count = stageData.details.evidence_count ?? 0;
      const recs = stageData.details.recommendation_chunks_count ?? 0;
      detailsStr = `${count} chunks (${recs} recs)${dur ? " • " + dur : ""}`;
    } else if (stageKey === "reranking" && stageData.details) {
      const count = stageData.details.final_evidence_count ?? 0;
      const boosted = stageData.details.recommendation_boost_applied ? "+Prior Boost" : "Standard";
      detailsStr = `${count} ranked (${boosted})`;
    } else if (stageKey === "generation" && stageData.details) {
      const model = stageData.details.model ? `${stageData.details.model}` : "";
      detailsStr = `${model}${dur ? (model ? " • " : "") + dur : ""}`;
    } else if (stageKey === "claim_verification" && stageData.details) {
      const verified = stageData.details.verified_claims ?? 0;
      const total = stageData.details.total_claims ?? 0;
      detailsStr = `${verified} / ${total} claims verified`;
    } else if (stageKey === "citation_integrity" && stageData.details) {
      const count = stageData.details.citation_count ?? 0;
      const recCount = stageData.details.recommendation_count ?? 0;
      detailsStr = `${count} citations (${recCount} direct recs)`;
    }

    return {
      status: "completed",
      badgeText: dur ? `Completed (${dur})` : "Completed",
      detailsText: detailsStr,
    };
  };

  return (
    <div className="glass-card pipeline-visualizer">
      <div
        className="pipeline-header"
        onClick={() => setIsExpanded(!isExpanded)}
        style={{ cursor: "pointer" }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
          <Activity size={18} className={isLoading ? "spinner" : ""} style={{ color: "var(--accent-blue)" }} />
          <div>
            <h3 className="pipeline-title">
              {isArabic ? "سجل ومسار تدفق الأدلة السريرية" : "Clinical Evidence Pipeline Journey"}
            </h3>
            <span className="pipeline-subtitle">
              {isLoading
                ? (isArabic ? `حالة الطلب الحية: ${loadingStage}` : `Live Client Progress: ${loadingStage}`)
                : (isArabic ? "مسار معتمد من الخادم مع قياسات التدقيق الحقيقية" : "Server-verified execution trace with real audit metrics")}
            </span>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          {trace?.timing?.total_ms && (
            <span className="pipeline-timing-badge">
              <Clock size={12} /> {trace.timing.total_ms.toFixed(0)}ms
            </span>
          )}
          <button
            type="button"
            className="toggle-expand-btn"
            aria-label="Toggle pipeline view"
          >
            {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>
      </div>

      {isExpanded && (
        <div className="pipeline-stages-grid">
          {STAGES.map((stage) => {
            const stageKey = stage.id;
            const stageState = getStageState(stageKey);
            const Icon = stage.icon;

            return (
              <div
                key={stage.id}
                className={`pipeline-stage-card stage-${stageState.status}`}
              >
                <div className="stage-top-row">
                  <div className="stage-icon-wrap">
                    <Icon size={16} />
                  </div>
                  <span className={`stage-status-pill pill-${stageState.status}`}>
                    {stageState.status === "running" && <Loader2 size={10} className="spinner" />}
                    {stageState.status === "completed" && <CheckCircle2 size={10} />}
                    {stageState.status === "skipped" && <MinusCircle size={10} />}
                    {stageState.status === "failed" && <AlertCircle size={10} />}
                    <span>{stageState.badgeText}</span>
                  </span>
                </div>

                <div className="stage-content">
                  <div className="stage-label">
                    {isArabic ? stage.labelAr : stage.labelEn}
                  </div>
                  <div className="stage-subtitle">
                    {isArabic ? stage.subtitleAr : stage.subtitleEn}
                  </div>
                  {stageState.detailsText && (
                    <div className="stage-details">
                      {stageState.detailsText}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
