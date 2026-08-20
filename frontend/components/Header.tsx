"use client";

import React from "react";
import { Activity, ShieldCheck, Database } from "lucide-react";

export const Header: React.FC = () => {
  return (
    <header className="header">
      <div className="container header-content">
        <div className="logo-group">
          <div className="logo-icon">
            <Activity size={24} />
          </div>
          <div>
            <h1 className="logo-title">Medical Evidence RAG</h1>
            <p className="logo-subtitle">Adult Primary Hypertension Clinical Decision Support</p>
          </div>
        </div>

        <div className="badges-group">
          <span className="guideline-badge badge-nice">
            <ShieldCheck size={14} /> NICE NG136
          </span>
          <span className="guideline-badge badge-who">
            <Database size={14} /> WHO Guideline 2021
          </span>
        </div>
      </div>
    </header>
  );
};
