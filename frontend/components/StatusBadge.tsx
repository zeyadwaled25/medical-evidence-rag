"use client";

import React from "react";
import { CheckCircle2, AlertTriangle, XCircle, AlertOctagon, HelpCircle, ServerCrash, Clock, WifiOff } from "lucide-react";
import { AnswerStatus } from "../types";

interface StatusBadgeProps {
  status: AnswerStatus;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  switch (status) {
    case "answered":
      return (
        <span className="status-pill status-answered">
          <CheckCircle2 size={14} /> Answered & Grounded
        </span>
      );
    case "partially_supported":
      return (
        <span className="status-pill status-partially_supported">
          <AlertTriangle size={14} /> Partially Supported
        </span>
      );
    case "insufficient_evidence":
      return (
        <span className="status-pill status-insufficient_evidence">
          <AlertOctagon size={14} /> Insufficient Evidence
        </span>
      );
    case "out_of_scope":
      return (
        <span className="status-pill status-out_of_scope">
          <XCircle size={14} /> Out of Scope (Refusal)
        </span>
      );
    case "conflicting_evidence":
      return (
        <span className="status-pill status-conflicting_evidence">
          <HelpCircle size={14} /> Conflicting Evidence
        </span>
      );
    case "generation_error":
      return (
        <span className="status-pill status-generation_error">
          <ServerCrash size={14} /> Generation Error
        </span>
      );
    case "request_timeout":
      return (
        <span className="status-pill status-request_timeout">
          <Clock size={14} /> Request Timeout
        </span>
      );
    case "service_not_ready":
      return (
        <span className="status-pill status-service_not_ready">
          <ServerCrash size={14} /> Service Unavailable
        </span>
      );
    case "network_error":
      return (
        <span className="status-pill status-network_error">
          <WifiOff size={14} /> Network Error
        </span>
      );
    default:
      return (
        <span className="status-pill status-answered">
          <CheckCircle2 size={14} /> {status}
        </span>
      );
  }
};
