"use client";

import React, { useState } from "react";
import { Search, Loader2, Sparkles, AlertCircle } from "lucide-react";

interface QueryInputProps {
  onSubmit: (query: string) => void;
  isLoading: boolean;
  loadingStage?: string;
}

interface DemoScenario {
  id: string;
  category: string;
  badge: string;
  title: string;
  subtitle: string;
  query: string;
  lang: "en" | "ar";
}

const DEMO_SCENARIOS: DemoScenario[] = [
  {
    id: "grounded_en",
    category: "🩺 Grounded Clinical Answer",
    badge: "NICE NG136",
    title: "CVD Risk & Organ Damage Tests",
    subtitle: "Demonstrates fully grounded clinical answer with traceable citations",
    query: "What cardiovascular risk assessment and target organ tests should be offered to adults with hypertension?",
    lang: "en",
  },
  {
    id: "multi_source",
    category: "⚖️ Multi-Source Comparison",
    badge: "NICE vs WHO",
    title: "BP Target Thresholds",
    subtitle: "Demonstrates cross-guideline synthesis with strict source attribution",
    query: "Compare the blood pressure treatment targets for adults under 80 in NICE and WHO guidelines.",
    lang: "en",
  },
  {
    id: "arabic_limitation",
    category: "🌍 Arabic Safe Limitation",
    badge: "Safe Refusal",
    title: "Step 1 Pharmacotherapy (العربية)",
    subtitle: "Demonstrates safe limitation: system safely refuses when retrieval confidence is low",
    query: "ما هو الدواء الأول الموصى به لارتفاع ضغط الدم لدى البالغين من أصل أفريقي أو الذين تزيد أعمارهم عن 55 عاماً وفق نايس؟",
    lang: "ar",
  },
  {
    id: "step4_htn",
    category: "💊 Resistant Hypertension",
    badge: "Step 4 Protocol",
    title: "Potassium Threshold Criteria",
    subtitle: "Demonstrates preservation of specific clinical conditions without oversimplification",
    query: "What drug is recommended at Step 4 for resistant hypertension when blood potassium is 4.5 mmol/l or lower?",
    lang: "en",
  },
  {
    id: "oos_en",
    category: "🛡️ Out of Scope (EN)",
    badge: "Instant Refusal",
    title: "Bacterial Pneumonia",
    subtitle: "Guardrail 1 catches non-hypertension query in ~2ms with zero hallucination",
    query: "What antibiotic should be prescribed for bacterial pneumonia in adults?",
    lang: "en",
  },
  {
    id: "oos_ar",
    category: "🛡️ Out of Scope (AR)",
    badge: "رفض فوري",
    title: "طوارئ احتشاء القلب الحاد",
    subtitle: "كشف فوري لاستفسارات الطوارئ خارج نطاق ارتفاع ضغط الدم الأولي",
    query: "كيف يتم التعامل مع احتشاء عضلة القلب الحاد في قسم الطوارئ؟",
    lang: "ar",
  },
  {
    id: "ambiguous",
    category: "🔍 Ambiguous Query",
    badge: "Confidence Check",
    title: "Broad Blood Pressure Overview",
    subtitle: "Demonstrates calibrated confidence handling on broad/underspecified questions",
    query: "Tell me about blood pressure",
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

  const handleSelectScenario = (scenarioQuery: string) => {
    if (isLoading) return;
    setQuery(scenarioQuery);
    onSubmit(scenarioQuery);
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

        {/* Demo Scenarios Section */}
        <div style={{ marginBottom: "1.25rem" }}>
          <div className="demo-scenarios-header">
            <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
              <Sparkles size={13} style={{ color: "var(--accent-cyan)" }} />
              <span style={{ fontWeight: 600, fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                Verified Live Demo Scenarios:
              </span>
            </div>
            <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              Click any scenario to test the real trust pipeline
            </span>
          </div>

          <div className="demo-scenarios-grid">
            {DEMO_SCENARIOS.map((scenario) => (
              <button
                key={scenario.id}
                type="button"
                className={`scenario-card ${scenario.lang === "ar" ? "scenario-ar" : ""}`}
                onClick={() => handleSelectScenario(scenario.query)}
                disabled={isLoading}
              >
                <div className="scenario-top">
                  <span className="scenario-category">{scenario.category}</span>
                  <span className="scenario-badge">{scenario.badge}</span>
                </div>
                <div className="scenario-title">{scenario.title}</div>
                <div className="scenario-subtitle">{scenario.subtitle}</div>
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
