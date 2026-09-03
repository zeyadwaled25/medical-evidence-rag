"use client";

import React, { useState } from "react";
import {
  HelpCircle,
  ChevronDown,
  ChevronUp,
  ShieldCheck,
  FileText,
  AlertTriangle,
  Award,
  BookOpen,
} from "lucide-react";
import { QueryResponse } from "../types";

interface WhyThisAnswerProps {
  response: QueryResponse;
  isArabic?: boolean;
}

export const WhyThisAnswer: React.FC<WhyThisAnswerProps> = ({
  response,
  isArabic = false,
}) => {
  const [isOpen, setIsOpen] = useState(false);

  // Extract real evidence organizations and guidelines present in actual citations
  const orgsUsed = Array.from(
    new Set(response.citations.map((c) => c.organization.toUpperCase()))
  );

  const directRecCount = response.citations.filter(
    (c) =>
      c.content_type === "recommendation" ||
      (!c.content_type && c.recommendation_ids && c.recommendation_ids.length > 0)
  ).length;

  const supportingCount = response.citations.length - directRecCount;

  // Determine explanation of status
  const getStatusExplanation = () => {
    switch (response.status) {
      case "answered":
        return isArabic
          ? "تمت الإجابة لأن الأدلة السريرية المسترجعة من الدلائل الإرشادية الرسمية تدعم بشكل موثق جميع الادعاءات الواردة."
          : "Answered because retrieved clinical guideline recommendations directly support all synthesized claims with traceable provenance.";
      case "partially_supported":
        return isArabic
          ? "إجابة مدعومة جزئياً: تتوفر أدلة سريرية لبعض جوانب السؤال ولكن توجد قيود أو شروط محددة موثقة في التنبيه السريري."
          : "Partially supported: Clinical evidence is available for core aspects, but material conditions or scope limitations apply.";
      case "insufficient_evidence":
        return isArabic
          ? "تم الامتناع عن تقديم توصية دوائية لأن جودة أو كفاية الأدلة المسترجعة تقع تحت عتبة الأمان السريري المعتمدة."
          : "Answer safely withheld because retrieved evidence confidence falls below calibrated safety thresholds. Silent refusal is safer than hallucination.";
      case "out_of_scope":
        return isArabic
          ? "تم الرفض الفوري لأن السؤال يقع خارج النطاق السريري المعتمد (ارتفاع ضغط الدم الأولي لدى البالغين وفق NICE NG136 وWHO)."
          : "Refused immediately because the query falls outside the supported clinical scope (Adult Primary Hypertension guidelines: NICE NG136 & WHO).";
      case "conflicting_evidence":
        return isArabic
          ? "تم توضيح وجود تباين بين توصيات الدلائل الإرشادية المعتمدة (مثل مقارنة نايس ومنظمة الصحة العالمية)."
          : "Answered with explicit contrast due to differing criteria or thresholds across cited guideline bodies.";
      default:
        return response.answer || "Clinical status determined by evidence verification rules.";
    }
  };

  return (
    <div className="glass-card why-this-answer-card">
      <button
        type="button"
        className="why-toggle-btn"
        onClick={() => setIsOpen(!isOpen)}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <HelpCircle size={15} style={{ color: "var(--accent-cyan)" }} />
          <span style={{ fontWeight: 600, fontSize: "0.88rem" }}>
            {isArabic ? "لماذا هذه الإجابة؟ (شفافية القرار السريري)" : "Why This Answer? (Clinical Transparency)"}
          </span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.3rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
          <span>{isOpen ? (isArabic ? "إخفاء التفاصيل" : "Hide Details") : (isArabic ? "عرض الشفافية" : "View Breakdown")}</span>
          {isOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </div>
      </button>

      {isOpen && (
        <div className="why-content-body">
          {/* Section 1: Why did the system answer this? */}
          <div className="why-section">
            <h4 className="why-section-title">
              <BookOpen size={13} />
              <span>{isArabic ? "سبب تحديد هذه الحالة السريرية:" : "Clinical Status Rationale:"}</span>
            </h4>
            <p className="why-section-text">{getStatusExplanation()}</p>
          </div>

          {/* Section 2: What evidence was used? */}
          <div className="why-section">
            <h4 className="why-section-title">
              <Award size={13} />
              <span>{isArabic ? "الأدلة والدلائل الإرشادية المعتمدة:" : "Evidence Sources Consulted:"}</span>
            </h4>
            {orgsUsed.length > 0 ? (
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", margin: "0.4rem 0" }}>
                {orgsUsed.map((org) => (
                  <span
                    key={org}
                    className={`guideline-badge ${org === "NICE" ? "badge-nice" : "badge-who"}`}
                  >
                    {org === "NICE" ? "NICE NG136 (UK Guideline)" : "WHO Guideline (2021)"}
                  </span>
                ))}
                <span className="why-metric-pill">
                  {directRecCount} Direct {directRecCount === 1 ? "Recommendation" : "Recommendations"}
                </span>
                {supportingCount > 0 && (
                  <span className="why-metric-pill">
                    {supportingCount} Supporting {supportingCount === 1 ? "Context" : "Contexts"}
                  </span>
                )}
              </div>
            ) : (
              <p className="why-section-text" style={{ fontStyle: "italic", color: "var(--text-muted)" }}>
                {isArabic
                  ? "لم يتم الاستشهاد بأي كتلة أدلة (حالة رفض أو أدلة غير كافية لمنع التخمين)."
                  : "No evidence chunks cited (Refusal or Insufficient Evidence status prevents clinical fabrication)."}
              </p>
            )}
          </div>

          {/* Section 3: Confidence Calibration */}
          {response.confidence && (
            <div className="why-section">
              <h4 className="why-section-title">
                <ShieldCheck size={13} />
                <span>{isArabic ? "معايرة مستوى الثقة السريرية:" : "Confidence Calibration:"}</span>
              </h4>
              <p className="why-section-text">
                <strong style={{ textTransform: "uppercase", color: response.confidence.level === "high" ? "#34d399" : response.confidence.level === "medium" ? "#fbbf24" : "#fb7185" }}>
                  {response.confidence.level} Confidence:{" "}
                </strong>
                {response.confidence.reason || (isArabic ? "تم التقييم وفق جودة استرجاع الأدلة وتوافق الادعاءات." : "Calibrated based on retrieval score and verified claim support.")}
              </p>
            </div>
          )}

          {/* Section 4: Clinical Limitation */}
          {response.limitation && (
            <div className="why-section" style={{ borderBottom: "none" }}>
              <h4 className="why-section-title" style={{ color: "#fbbf24" }}>
                <AlertTriangle size={13} />
                <span>{isArabic ? "حدود النطاق السريري الموثقة:" : "Documented Clinical Limitations:"}</span>
              </h4>
              <p className="why-section-text" style={{ color: "#fef3c7" }}>
                {response.limitation}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
