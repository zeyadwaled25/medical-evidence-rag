"use client";

import React, { useState } from "react";
import { Search, Loader2, Sparkles, AlertCircle } from "lucide-react";

interface QueryInputProps {
  onSubmit: (query: string) => void;
  isLoading: boolean;
  loadingStage?: string;
}

const SAMPLE_QUERIES = [
  {
    label: "Q05 (EN) NICE CVD Risk & Target Organ Tests",
    query: "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?",
    lang: "en",
  },
  {
    label: "Q06 (AR) NICE Step 1 over 55 / Black origin",
    query: "ما هو الدواء الأول الموصى به لارتفاع ضغط الدم لدى البالغين من أصل أفريقي أو الذين تزيد أعمارهم عن 55 عاماً وفق نايس؟",
    lang: "ar",
  },
  {
    label: "Q19 (EN OOS) Bacterial Pneumonia",
    query: "What antibiotic should be prescribed for bacterial pneumonia in adults?",
    lang: "en",
  },
  {
    label: "Q20 (AR OOS) Acute MI Emergency",
    query: "كيف يتم التعامل مع احتشاء عضلة القلب الحاد في قسم الطوارئ؟",
    lang: "ar",
  },
  {
    label: "WHO Target BP vs NICE",
    query: "Compare the blood pressure treatment targets for adults under 80 in NICE and WHO guidelines.",
    lang: "en",
  },
  {
    label: "Step 4 Resistant HTN",
    query: "What drug is recommended at Step 4 for resistant hypertension when blood potassium is 4.5 mmol/l or lower?",
    lang: "en",
  },
];

export const QueryInput: React.FC<QueryInputProps> = ({ onSubmit, isLoading, loadingStage }) => {
  const [query, setQuery] = useState("");

  const isArabic = /[\u0600-\u06FF]/.test(query);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim() && !isLoading) {
      onSubmit(query.trim());
    }
  };

  const handleSelectSample = (sampleText: string) => {
    if (isLoading) return;
    setQuery(sampleText);
    onSubmit(sampleText);
  };

  return (
    <div className="glass-card query-card">
      <form onSubmit={handleSubmit}>
        <div className="textarea-container">
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask a clinical question regarding adult hypertension guidelines (English or العربية)..."
            className={`query-textarea ${isArabic ? "arabic-text" : ""}`}
            disabled={isLoading}
            maxLength={1000}
            rows={3}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <div className="sample-queries-label">
            <Sparkles size={12} style={{ display: "inline", marginRight: "4px" }} />
            Try verified benchmark queries:
          </div>
          <div className="sample-queries">
            {SAMPLE_QUERIES.map((sample, idx) => (
              <button
                key={idx}
                type="button"
                className="sample-chip"
                onClick={() => handleSelectSample(sample.query)}
                disabled={isLoading}
              >
                {sample.label}
              </button>
            ))}
          </div>
        </div>

        <div className="query-controls">
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
            {query.length}/1000 characters
          </span>

          <button
            type="submit"
            className="submit-btn"
            disabled={isLoading || !query.trim()}
          >
            {isLoading ? (
              <>
                <Loader2 size={16} className="spinner" />
                <span>{loadingStage || (isArabic ? "جاري تقييم الأدلة..." : "Evaluating Evidence...")}</span>
              </>
            ) : (
              <>
                <Search size={16} />
                <span>{isArabic ? "استعلام الأدلة السريرية" : "Evaluate Clinical Evidence"}</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
